#!/usr/bin/env python3
"""標準入力の各行に、冊子と同じ2文字の照合値をつける。"""
import sys

from reader import _line_hash

for line in sys.stdin:
    code = line.removesuffix('\n')
    print(_line_hash(code), code)
