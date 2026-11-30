"""Compact a LaTeX table of contents. Invoke between upLaTeX passes."""

import argparse
from pathlib import Path
import re


SIGNATURE = "% Compact booklet contents\n"
TOKENS = re.compile(r"\\contentsline(?![A-Za-z@])|\\(?:notoc|BookletTocStop)(?![A-Za-z@])"
                    r"|^[ \t]*%?[ \t]*notoc[ \t]*%?[ \t]*$", re.MULTILINE)
NUMBER = re.compile(r"\s*(?:\\protect\s*)?\\numberline(?![A-Za-z@])\s*")
STOP_TITLE = re.compile(r"\\(?:notoc|BookletTocStop)(?![A-Za-z@])")


def _group(source, start):
    """Read a braced TeX argument, respecting nested groups and escaped braces."""
    while start < len(source) and source[start].isspace():
        start += 1
    if source[start:start + 1] != "{":
        raise ValueError(f"Expected a braced argument at character {start}")
    pos = start + 1
    depth = 1
    while pos < len(source):
        char = source[pos]
        if char == "\\":
            pos += 2
            continue
        if char == "%":
            newline = source.find("\n", pos)
            pos = len(source) if newline < 0 else newline + 1
            continue
        if char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return source[start + 1:pos], pos + 1
        pos += 1
    raise ValueError(f"Unclosed braced argument at character {start}")


def _entries(source):
    pos = 0
    while match := TOKENS.search(source, pos):
        if match.group() != r"\contentsline":
            break
        kind, pos = _group(source, match.end())
        title, pos = _group(source, pos)
        page, pos = _group(source, pos)
        number = ""
        if prefix := NUMBER.match(title):
            number, end = _group(title, prefix.end())
            title = title[end:]
        title = title.strip()
        if kind == "notoc" or title.casefold() == "notoc" or STOP_TITLE.search(title):
            break
        yield kind, number, title, page


def _subsections(items):
    listing = r"\quad " + r"\BookletTocSep{}".join(items)
    return rf"\contentsline{{subsection}}{{{listing}}}{{}}{{}}%"


def format_toc(source):
    """Return compact TeX. Both three- and four-argument contents lines work."""
    if source.startswith(SIGNATURE):
        return source
    output = [SIGNATURE.rstrip("\n")]
    items = []
    show = False
    for kind, number, title, page in _entries(source):
        if kind == "section":
            if items:
                output.append(_subsections(items))
                items = []
            show = not (number == "1" and title.casefold() == "top")
            if show:
                label = rf"\numberline{{{number}}}" if number else ""
                output.append(rf"\contentsline{{section}}{{{label}{title}}}{{{page}}}{{}}%")
        elif kind == "subsection" and show:
            items.append(rf"\BookletTocItem{{{title}}}{{{page}}}")
    if items:
        output.append(_subsections(items))
    return "\n".join(output) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("toc", type=Path, help="the .toc file to rewrite")
    path = parser.parse_args().toc
    source = path.read_text(encoding="utf-8")
    output = format_toc(source)
    if output != source:
        path.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
