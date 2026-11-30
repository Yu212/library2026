#!/usr/bin/env python3
"""A4二段組の冊子を、編集可能なTypstソースとPDFに組む。"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import unicodedata

from manuscript import markdown
from reader import C_EXTENSIONS, sections, statistics

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = dict(header="library", top_margin="15mm", bottom_margin="5mm",
                left_margin="5mm", right_margin="5mm")
LEXERS = {"cpp": "cpp", "py": "python", "rs": "rust", "sh": "python"}

CODE_CELL = 7.970 * 0.6
HASH_WIDTH = 10.940


def string(value):
    return json.dumps(value, ensure_ascii=False)


def plain(value):
    return "#text(" + string(value) + ")"


def points(value):
    match = re.fullmatch(r"(-?(?:\d+(?:\.\d*)?|\.\d+))\s*(?:true)?(mm|cm|in|pt|bp)", value.strip())
    if not match:
        raise ValueError(f"対応していない余白です {value}")
    units = {"mm": 72 / 25.4, "cm": 72 / 2.54, "in": 72, "pt": 72 / 72.27, "bp": 1}
    return float(match[1]) * units[match[2]]


def highlighted(lines, ext):
    from pygments.lexers import get_lexer_by_name
    from pygments.styles import get_style_by_name

    if ext not in LEXERS:
        raise ValueError(f"未対応の原稿形式です .{ext}")
    lexer = get_lexer_by_name(LEXERS[ext])
    style = get_style_by_name("vs")
    result = [[] for _ in lines]
    row = 0
    for _, token, value in lexer.get_tokens_unprocessed("\n".join(lines)):
        color = style.style_for_token(token)["color"]
        for i, piece in enumerate(value.split("\n")):
            row += bool(i)
            if piece:
                result[row].append((color, piece))
    return result


def char_width(ch):
    if unicodedata.combining(ch):
        return 0
    return 7.372 if unicodedata.east_asian_width(ch) in ("W", "F") else CODE_CELL


def segment(color, value, wide):
    content = plain(value.replace(" ", "\u00a0"))
    if wide:
        content = "#jp[" + content + "]"
    return "#ink(" + string(color) + ")[" + content + "]" if color else content


def wrap_code(parts, width, label):
    if not parts:
        # 行末のバックスラッシュに続く空行も紙面に1行残す。
        yield f"#code-row({string(label)}, {HASH_WIDTH:.3f}pt, false, false)[]"
        return
    chars = []
    for color, part in parts:
        for ch in part:
            if ch == "\t":
                chars.extend([(color, " ")] * (2 - len(chars) % 2))
            else:
                chars.append((color, ch))
    indent = 0
    while indent < len(chars) and chars[indent][1] == " ":
        indent += 1
    start = 0
    while start < len(chars):
        continued = start > 0
        offset = min((4 + indent) * CODE_CELL, width / 2) if continued else HASH_WIDTH
        end = start
        used = 0
        while end < len(chars) and used + char_width(chars[end][1]) <= width - offset:
            used += char_width(chars[end][1])
            end += 1
        if end < len(chars):
            while end > start + 1 and used > width - offset - CODE_CELL:
                end -= 1
                used -= char_width(chars[end][1])
        end = max(end, start + 1)
        runs = []
        for color, ch in chars[start:end]:
            wide = unicodedata.east_asian_width(ch) in ("W", "F")
            if runs and (color, wide) == runs[-1][:2]:
                runs[-1][2].append(ch)
            else:
                runs.append((color, wide, [ch]))
        body = "".join(segment(color, "".join(value), wide) for color, wide, value in runs)
        yield (f"#code-row({string(label if not continued else '')}, {offset:.3f}pt, "
               f"{str(continued).lower()}, {str(end < len(chars)).lower()})[{body}]")
        start = end


def code(entry, width):
    out = ["#rule(sticky: true)"]
    for label, line, parts in zip(entry["hashes"], entry["lines"], highlighted(entry["lines"], entry["ext"])):
        if not entry["literal"] and re.search(r"@[^@]+@", line):
            # Inline typeset fragments retain the hash of the original input.
            pieces = re.split(r"(@[^@]+@)", line)
            content = "".join(p[1:-1] if p.startswith("@") and p.endswith("@")
                              else plain(p.expandtabs(2).replace(" ", "\u00a0")) for p in pieces)
            out.append(f'#block(above: 0pt, below: 0pt)[#box(width: {HASH_WIDTH}pt)[#text(size: 6.077pt, {string(label)})]{content}]')
        else:
            out.extend(wrap_code(parts, width, label))
    return out + ["#rule()"]


def render(items, titles, config):
    dims = {edge: points(config[edge + "_margin"]) for edge in ("left", "right", "top", "bottom")}
    width = (210 * 72 / 25.4 - dims["left"] - dims["right"] - .996) / 2
    if width < 4 * CODE_CELL:
        raise ValueError("余白が広すぎてコードを組めません")
    out = [f"#let {edge}-margin = {value:.5f}pt" for edge, value in dims.items()]
    header = config["header"]
    out.append("#let header-text = [" + (header if "$" in header else plain(header)) + "]")
    out.append(Path(__file__).with_name("layout.typ").read_text())
    toc, body = [], []
    stopped = False
    for n, (name, entries) in enumerate(items, 1):
        chapter = plain(name)
        show = not stopped and (n != 1 or name.lower() != "top")
        if show:
            toc.append(f'#chapter-toc("{n}", [{chapter}], <chapter-{n}>)')
        body.append(f'#heading(level: 1)[{n}#h(1em){chapter}] <chapter-{n}>')
        toc_items = []
        for i, entry in enumerate(entries, 1):
            path = entry["path"]
            literal = path in titles
            entry["literal"] |= literal
            title = titles.get(path, entry["title"])
            if literal or not entry["markup_title"]:
                title = plain(title)
            anchor = f"item-{n}-{i}"
            if entry["stop_toc"]:
                stopped = True
            if show and not stopped:
                toc_items.append(f"#toc-item([{title}], <{anchor}>)")
            body.append(f"#heading(level: 2)[{n}.{i}#h(1em){title}] <{anchor}>")
            ext = entry["ext"]
            try:
                if ext in ("md", "typ"):
                    content = markdown(entry["body"]) if ext == "md" else entry["body"]
                    body.append("#prose[\n" + content + "\n]")
                    if "<booklet-toc-stop>" in content:
                        stopped = True
                else:
                    if ext in C_EXTENSIONS:
                        entry["ext"] = "cpp"
                    body.extend(code(entry, width))
            except (ValueError, KeyError) as exc:
                raise ValueError(f"{path}: {exc}") from exc
        if toc_items:
            toc.append("#entry-list[" + " / ".join(toc_items) + "]")
    return "\n".join(out + toc + body) + "\n"


def main(read_sections=sections):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--src", type=Path, default=ROOT / "src")
    parser.add_argument("--titles", type=Path, default=ROOT / "titles.json")
    parser.add_argument("--config", type=Path, default=ROOT / "config.json")
    parser.add_argument("--output", type=Path, default=ROOT / "build/library.pdf")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--source-only", action="store_true")
    mode.add_argument("--stat", action="store_true")
    parser.add_argument("--num", type=int, default=25, help="分量順に表示する原稿数")
    parser.add_argument("--font-path", type=Path, action="append", default=[])
    args = parser.parse_args()
    if args.output.suffix != ".pdf" and not (args.source_only and args.output.suffix == ".typ"):
        parser.error("出力は .pdf を指定してください。--source-only では .typ も使用できます")
    try:
        if args.stat:
            statistics(args.src, args.num)
            return
        config = dict(DEFAULTS)
        if args.config.is_file():
            config.update(json.loads(args.config.read_text()))
        titles = json.loads(args.titles.read_text()) if args.titles.is_file() else {}
        source = render(read_sections(args.src), titles, config)
        output = args.output.resolve()
        output.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=output.parent) as directory:
            tmp = Path(directory)
            typ = tmp / "booklet.typ"
            typ.write_text(source, encoding="utf-8")
            if not args.source_only:
                command = ["typst", "compile"]
                for path in args.font_path:
                    command.extend(["--font-path", str(path)])
                subprocess.run(command + [str(typ), str(tmp / "booklet.pdf")], check=True)
                os.replace(tmp / "booklet.pdf", output)
            os.replace(typ, output.with_suffix(".typ"))
        print(output.with_suffix(".typ") if args.source_only else output)
    except (KeyError, OSError, ValueError, subprocess.CalledProcessError) as error:
        parser.exit(1, f"{error}\n")


if __name__ == "__main__":
    main()
