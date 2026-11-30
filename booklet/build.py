#!/usr/bin/env python3
"""競技用の冊子を組版する。"""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import subprocess
import tempfile

from format_toc import format_toc
from reader import sections, _content
from typeset import render, _literal_text

ROOT = Path(__file__).resolve().parents[1]
DEFAULTS = dict(header='library', top_margin='15truemm', bottom_margin='5truemm',
                left_margin='5truemm', right_margin='5truemm')


def run(args, work):
    result = subprocess.run(args, cwd=work, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    if result.returncode:
        log = result.stdout.decode('utf-8', 'replace')
        raise ValueError(log[-9000:])


def statistics(root, limit):
    sizes = Counter()
    for path in root.rglob('*'):
        relative = path.relative_to(root)
        if not path.is_file() or any(part.endswith('ignore') for part in relative.parts):
            continue
        text = path.read_text(encoding='utf-8').split('==CONTENT==', 1)[-1]
        lines = _content(text.splitlines(), '.cpp' in path.name, False)
        sizes[relative.as_posix()] = 2 + sum(1 + (len(line) >= 59) for line in lines)
    total = sum(sizes.values())
    sizes['(TOC)'] = len(sizes) + 3
    print(f'{len(sizes)} 項目（目次を含む） / 本文 {total} 行 / 概算 {total / 182:.2f} ページ')
    percent = 0
    for name, size in sorted(sizes.items(), key=lambda kv: (kv[1], kv[0]), reverse=True)[:limit]:
        share = 100 * size / total if total else 0
        percent += share
        print(f'{size:5}行  {size / 182:.2f}ページ  {share:.2f}%（累計 {percent:.2f}%）  {name}')


def generate(args):
    if args.stat:
        statistics(args.src, args.num)
        return
    items = sections(args.src)
    titles = json.loads(args.titles.read_text()) if args.titles.is_file() else {}
    for _, entries in items:
        for entry in entries:
            if entry['ext'] == 'typ':
                raise ValueError(f"{entry['path']} はTypst原稿です。make typst で組版してください")
            if entry['path'] in titles:
                entry['title'] = _literal_text(titles[entry['path']])
                entry['literal'] = True
            if entry['ext'] in ('cc', 'c', 'hpp', 'h', 'hh', 'cxx'):
                entry['ext'] = 'cpp'
    config = dict(DEFAULTS)
    if args.config.exists():
        config.update(json.loads(args.config.read_text()))
    source = render(items, config)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.tex:
        args.output.with_suffix('.tex').write_text(source)
        return
    toc_cache = args.output.with_suffix('.toc')
    with tempfile.TemporaryDirectory(dir=args.output.parent) as tmp:
        work = Path(tmp).resolve()
        (work / 'library.tex').write_text(source)
        toc = work / 'library.toc'
        initial = args.toc or toc_cache
        if args.fast and initial.exists():
            toc.write_text(format_toc(initial.read_text()))
        env = ['uplatex', '-interaction=nonstopmode', '-halt-on-error', '-file-line-error',
               '-shell-escape', 'library.tex']
        for attempt in range(8):
            before = toc.read_bytes() if toc.exists() else None
            run(env, work)
            formatted = format_toc(toc.read_text()).encode()
            toc.write_bytes(formatted)
            if before == formatted or (attempt == 0 and args.fast and before is not None):
                break
        else:
            raise ValueError('目次のページ番号が収束しません')
        run(['dvipdfmx', '-o', 'library.pdf', 'library.dvi'], work)
        os.replace(work / 'library.pdf', args.output)
        os.replace(toc, toc_cache)
    print(args.output)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--src', type=Path, default=ROOT / 'src')
    p.add_argument('--config', type=Path, default=ROOT / 'config.json')
    p.add_argument('--titles', type=Path, default=ROOT / 'titles.json')
    p.add_argument('--output', type=Path, default=ROOT / 'build/library.pdf')
    mode = p.add_mutually_exclusive_group()
    mode.add_argument('--fast', action='store_true', help='保存済みの目次で1回だけ組版する')
    mode.add_argument('--stat', action='store_true')
    mode.add_argument('--tex', action='store_true', help='組版ソースを出力する')
    p.add_argument('--toc', type=Path, help='簡易ビルドで使う目次')
    p.add_argument('--num', type=int, default=25)
    args = p.parse_args()
    try:
        generate(args)
    except (OSError, ValueError, KeyError) as e:
        p.exit(1, f'{e}\n')


if __name__ == '__main__':
    main()
