"""Markdown原稿を冊子用のTypstに変換する。"""
import argparse
import json
from pathlib import Path
import subprocess

from reader import _header, visible_lines


def markdown(body):
    result = subprocess.run(["pandoc", "--sandbox", "-f", "markdown", "-t", "typst",
                             "--wrap=none", "--fail-if-warnings",
                             "--lua-filter", str(Path(__file__).with_name("check_markup.lua"))],
                            input=body, text=True, capture_output=True)
    if result.returncode:
        raise ValueError(result.stderr.strip())
    return result.stdout.strip()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if args.input.suffix != ".md" or args.output.suffix != ".typ":
        parser.error("入力には .md、出力には .typ を指定してください")
    try:
        options, lines = _header(args.input.read_text(encoding="utf-8-sig").splitlines())
        content = markdown("\n".join(visible_lines(lines))) + "\n"
        if "title" in options and "$" not in options["title"]:
            options["title"] = "#text(" + json.dumps(options["title"], ensure_ascii=False) + ")"
        if options:
            header = "".join(f"// {key}: {value}\n" for key, value in options.items())
            content = "// ==HEADER==\n" + header + "// ==CONTENT==\n" + content
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(content, encoding="utf-8")
    except (OSError, ValueError) as error:
        parser.exit(1, f"{error}\n")
