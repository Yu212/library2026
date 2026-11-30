"""旧原稿の表・数式を、編集できるTypstソースに変換する。"""
import argparse
from functools import lru_cache
import os
from pathlib import Path
import re
import subprocess

from reader import _header
from format_toc import _group


@lru_cache(maxsize=512)
def pandoc(text, syntax="latex+raw_tex"):
    if not text.strip():
        return ""
    command = [os.environ.get("PANDOC", "pandoc"), "--sandbox", "-f", syntax, "-t", "typst",
               "--wrap=none", "--fail-if-warnings",
               "--lua-filter", str(Path(__file__).with_name("require_native.lua").resolve())]
    try:
        result = subprocess.run(command, input=text, text=True, capture_output=True)
    except FileNotFoundError as error:
        raise ValueError("表・数式の移行には pandoc が必要です") from error
    if result.returncode:
        raise ValueError(result.stderr.strip())
    return result.stdout.strip()


def table(spec, body, macros):
    alignments = {"l": "left", "c": "center", "r": "right"}
    if not re.fullmatch(r"[lcr|]+", spec) or not re.search(r"[lcr]", spec):
        raise ValueError(f"列指定 {spec} は手動でTypstに移行してください")
    aligns = [alignments[col] for col in spec if col in alignments]
    n = len(aligns)
    parts = [f"#table(columns: {n}, align: ({', '.join(aligns)},), stroke: none,"]
    col = 0
    for token in spec:
        if token == "|":
            parts.append(f"  table.vline(x: {col}, stroke: 0.4pt),")
        else:
            col += 1
    row = 0
    for raw in re.split(r"\\\\", body):
        cells = raw.strip()
        if cells.startswith(r"\hline"):
            parts.append(f"  table.hline(y: {row}, stroke: 0.4pt),")
            cells = cells.removeprefix(r"\hline").strip()
        if not cells:
            continue
        fields = re.split(r"(?<!\\)&", cells)
        if len(fields) > n:
            raise ValueError(f"表の {row + 1} 行目が {n} 列に収まりません")
        fields.extend([""] * (n - len(fields)))
        parts.append("  " + ", ".join("[" + pandoc(macros + f) + "]" for f in fields) + ",")
        row += 1
    return "\n".join(parts + [")"])


# Pandoc does not retain the rules of tabular, itemize's custom markers,
# or TeX's column breaks and vertical skips. Translate those before the prose.
LAYOUT = re.compile(
    r"\\begin\{tabular\}\{([^{}]*)\}(.*?)\\end\{tabular\}"
    r"|\\newpage\b|\\vspace\*?\{(-?[\d.]+(?:pt|mm|cm|em))\}"
    r"|\\vskip\s*\\baselineskip"
    r"|\\renewcommand\{\\labelitemi{1,3}\}\{(□|\\textbullet)\}"
    r"|\\notoc\b", re.S)


def declarations(source):
    """Pass commands defined in preceding prose into separately converted table cells."""
    command = re.compile(r"\\(?:newcommand|renewcommand|providecommand)\*?\s*")
    pos = 0
    while match := command.search(source, pos):
        pos = match.end()
        if source[pos:pos + 1] == "{":
            _, pos = _group(source, pos)
        else:
            name = re.match(r"\\[A-Za-z@]+", source[pos:])
            if not name:
                raise ValueError("マクロ名を読み取れません")
            pos += name.end()
        options = re.match(r"\s*(?:\[[^\]]*\]\s*){0,2}", source[pos:])
        _, pos = _group(source, pos + options.end())
        yield source[match.start():pos] + "\n"


def convert(body, ext):
    if ext == "typ":
        return body
    if ext == "md":
        return pandoc(body, "markdown+pipe_tables+tex_math_dollars")
    source = re.sub(r"(?<!\\)%[^\n]*", "", body)
    source = re.sub(r"\{\\textbf\s+([^{}]+)\}", r"\\textbf{\1}", source)
    source = re.sub(r"\\rm\s*\{([^{}]*)\}", r"\\text{\1}", source)
    # In math mode a font declaration followed by plain words is an upright name.
    source = re.sub(r"\{\\rm\s+([^{}]*)\}", r"\\text{\1}", source)
    out = []
    start = 0
    macros = ""
    for match in LAYOUT.finditer(source):
        prose = source[start:match.start()]
        out.append(pandoc(macros + prose))
        macros += "".join(declarations(prose))
        if match[1] is not None:
            out.append(table(match[1], match[2], macros))
        elif match[3]:
            out.append(f"#v({match[3]})")
        elif match[4]:
            marker = "□" if match[4] == "□" else "•"
            out.append(f'#set list(marker: [{marker}])')
        elif match[0] == r"\newpage":
            out.append("#colbreak()")
        elif match[0] == r"\notoc":
            out.append("#metadata(none) <booklet-toc-stop>")
        else:
            out.append("#v(1em)")
        start = match.end()
    out.append(pandoc(macros + source[start:]))
    return "\n\n".join(part for part in out if part)


def manuscript_body(path):
    _, lines = _header(path.read_text(encoding="utf-8-sig").splitlines())
    active = True
    kept = []
    for line in lines:
        if "BEGIN IGNORE" in line:
            active = "END IGNORE" in line
        elif "END IGNORE" in line:
            active = True
        elif active:
            kept.append(line)
    return "\n".join(kept)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.input.suffix not in (".tex", ".md") or args.output.suffix != ".typ":
        parser.error("入力は .tex または .md、出力は .typ を指定してください")
    try:
        metadata, _ = _header(args.input.read_text(encoding="utf-8-sig").splitlines())
        title = metadata.get("title")
        body = convert(manuscript_body(args.input), args.input.suffix[1:])
        if title:
            body = "// ==HEADER==\n// title: " + convert(title, "tex") + "\n// ==CONTENT==\n" + body
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(body + "\n", encoding="utf-8")
    except (ValueError, OSError) as error:
        parser.exit(1, f"{error}\n")
