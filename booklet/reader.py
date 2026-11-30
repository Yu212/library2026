"""カテゴリ別の原稿を読み取り、紙面に載せる行と検算用ハッシュに変換する。"""

import base64
from collections import Counter
import hashlib
import re
from pathlib import Path


_BREAK_WORDS = ("{", "}", "if", "while", "for", "done")
C_EXTENSIONS = {"c", "cc", "cpp", "cxx", "h", "hh", "hpp"}
# コメントは空白、文字列はひとつのトークンとして指令の先頭と末尾を探す。
_CPP_TOKENS = re.compile(
    r'(?P<comment>/\*[\s\S]*?(?:\*/|\Z)|//(?:\\[ \t]*\n|[^\n])*)'
    r'|(?P<splice>\\[ \t]*\n)'
    r'|(?:u8|[uUL])?R"(?P<delimiter>[^\s()\\]{0,16})\([\s\S]*?\)(?P=delimiter)"'
    r"""|"(?:\\[\s\S]|[^"\\\n])*"|'(?:\\[\s\S]|[^'\\\n])*'"""
    r'|\n|%:|\w+|\S'
)
_TITLE_SEPARATOR = re.compile(r"[\s_-]")
_SYMBOLS = re.escape("=<>!?^|&%()[]{},;:*/+-")
_CPP_SPACES = (
    re.compile(rf"(?<!//)(\w) ([{_SYMBOLS}])"),
    re.compile(rf"(?<!//)([{_SYMBOLS}]) (\w)"),
    re.compile(rf"([{_SYMBOLS}]) ([{_SYMBOLS}])"),
)
_METADATA = re.compile(r"^\s*(?://+|/\*+|\*+|#+|%+|--+)?\s*([\w-]+)\s*:\s*(.*?)\s*$")


def _title(name: str) -> str:
    words = _TITLE_SEPARATOR.split(name.lower())
    if words[0].isdigit():
        words = words[1:]
    return " ".join(words)


def _header(lines: list[str]) -> tuple[dict[str, str], list[str]]:
    start = next((i for i, line in enumerate(lines) if "==HEADER==" in line), None)
    if start is None:
        return {}, lines
    end = next((i for i in range(start + 1, len(lines)) if "==CONTENT==" in lines[i]), None)
    if end is None:
        return {}, lines
    options = {}
    for line in lines[start + 1:end]:
        match = _METADATA.fullmatch(line.rstrip().removesuffix("*/").rstrip())
        if match:
            options[match[1].lower()] = match[2].strip()
    return options, lines[end + 1:]


def _cpp_spacing(line: str) -> str:
    code, marker, comment = line.partition("//")
    # 各段階で左右の文字も消費し、文字を共有する候補は同時に処理しない。
    for pattern in _CPP_SPACES:
        code = pattern.sub(r"\1\2", code)
    return code + marker + comment


def _can_join(previous: str, line: str) -> bool:
    before_comment = line.partition("//")[0].strip()
    if re.fullmatch(r"[ }]*}[ }]*", previous) and all(ch in "}; \t" for ch in before_comment):
        return True
    if "//" in previous or len(previous) + len(line.strip()) > 59:
        return False
    return not (any(word in previous for word in _BREAK_WORDS)
                or any(word in line for word in _BREAK_WORDS))


def visible_lines(lines):
    ignoring = False
    for line in lines:
        if "BEGIN IGNORE" in line:
            ignoring = "END IGNORE" not in line
        elif "END IGNORE" in line:
            ignoring = False
        elif not ignoring:
            yield line


def _directive_rows(lines: list[str]) -> set[int]:
    protected = set()
    first_token = None
    start = row = 0
    for match in _CPP_TOKENS.finditer("\n".join(lines)):
        token = match[0]
        if token == "\n":
            if first_token in ("#", "%:"):
                protected.update(range(start, row + 1))
            start = row + 1
            first_token = None
        elif first_token is None and match.lastgroup not in ("comment", "splice"):
            first_token = token
        row += token.count("\n")
    if first_token in ("#", "%:"):
        protected.update(range(start, len(lines)))
    return protected


def _content(lines: list[str], cpp_spacing: bool, nowrap: bool, *, ext: str) -> list[str]:
    result = []
    lines = list(visible_lines("\n".join(lines).lstrip().split("\n")))
    protected = _directive_rows(lines) if ext in C_EXTENSIONS else set()
    can_join = False
    for row, raw in enumerate(lines):
        line = raw.rstrip()
        if row in protected:
            result.append(line)
            can_join = False
            continue
        if not line:
            continue
        if cpp_spacing:
            line = _cpp_spacing(line)
        if can_join and _can_join(result[-1], line):
            result[-1] += line.strip()
        else:
            result.append(line)
        can_join = not nowrap
    if result:
        result[0] = result[0].lstrip()
        result[-1] = result[-1].rstrip()
    return result


def _line_hash(line: str) -> str:
    if "# chmod" in line:
        line = line.partition("#")[0]
    code = line.partition("//")[0].replace(" ", "") + "\n"
    digest = hashlib.md5(code.encode("utf-8")).digest()
    return base64.b64encode(digest).decode("ascii")[:2]


def _entry(path: Path, root: Path) -> dict:
    try:
        source = path.read_text(encoding="utf-8-sig")
    except UnicodeDecodeError as exc:
        raise ValueError(f"原稿 {path} を UTF-8 で読み取れません。") from exc
    except OSError as exc:
        raise ValueError(f"原稿 {path} を読み取れません。{exc.strerror}") from exc
    options, body = _header(source.splitlines())
    name = path.name.lower()
    ext = path.suffix.lstrip(".").lower()
    entry = {
        "title": options.get("title") or _title(path.stem),
        "path": path.relative_to(root).as_posix(),
        "literal": bool(options.get("literal")),
        "ext": ext,
        "markup_title": "title" in options and (ext == "typ" or "$" in options["title"]),
        "stop_toc": options.get("toc") == "stop",
    }
    if ext in ("md", "typ"):
        entry["body"] = "\n".join(visible_lines(body))
    else:
        lines = _content(body, ".cpp" in name and "embed" not in name, bool(options.get("nowrap")), ext=ext)
        entry.update(lines=lines, hashes=[_line_hash(line) for line in lines])
    return entry


def _children(directory: Path) -> list[Path]:
    try:
        return sorted(path for path in directory.iterdir() if not path.name.endswith("ignore"))
    except OSError as exc:
        raise ValueError(f"入力ディレクトリ {directory} の一覧を読み取れません。{exc.strerror}") from exc


def sections(root: Path) -> list[tuple[str, list[dict]]]:
    """root 直下のカテゴリと、その直下にある各原稿をファイル名順で返す。"""
    return [
        (_title(category.name), [_entry(path, root) for path in _children(category) if path.is_file()])
        for category in _children(root) if category.is_dir()
    ]


def statistics(root, limit):
    sizes = Counter()
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if not path.is_file() or any(part.endswith('ignore') for part in relative.parts):
            continue
        text = path.read_text(encoding='utf-8-sig').split('==CONTENT==', 1)[-1]
        lines = _content(text.splitlines(), '.cpp' in path.name, False, ext=path.suffix[1:].lower())
        sizes[relative.as_posix()] = 2 + sum(1 + (len(line) >= 59) for line in lines)
    total = sum(sizes.values())
    sizes['(TOC)'] = len(sizes) + 3
    print(f'{len(sizes)} 項目（目次を含む） / 本文 {total} 行 / 概算 {total / 182:.2f} ページ')
    percent = 0
    for name, size in sorted(sizes.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)[:limit]:
        share = 100 * size / total if total else 0
        percent += share
        print(f'{size:5}行  {size / 182:.2f}ページ  {share:.2f}%（累計 {percent:.2f}%）  {name}')
