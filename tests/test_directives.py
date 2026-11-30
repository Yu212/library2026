import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "booklet"))
from build import wrap_code
from reader import _entry, _line_hash


class DirectiveTests(unittest.TestCase):
    def printed(self, lines, filename="test.cpp"):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / filename
            path.write_text("\n".join(lines) + "\n", encoding="utf-8")
            return _entry(path, root)

    def test_directives_separate_code_on_both_sides(self):
        lines = [
            "int a;", "#pragma once", '  # include "a b.hpp"', "# define VALUE (1)",
            "#if VALUE", "int b;", "#else", "int c;", "#endif", "int d;", "int e;",
        ]
        for ext in ("c", "cc", "cpp", "cxx", "h", "hh", "hpp"):
            with self.subTest(ext=ext):
                entry = self.printed(lines, "test." + ext)
                self.assertEqual(entry["lines"], lines[:-2] + ["int d;int e;"])
                self.assertEqual(entry["hashes"], [_line_hash(line) for line in entry["lines"]])

    def test_macro_continuations_and_terminating_blank_line(self):
        lines = [
            "#define ADD(x) \\", "  ((x) + \\", "   +1)", "int value = ADD(2);",
            "#define EMPTY \\", "", "int a;", "int b;",
        ]
        entry = self.printed(lines)
        self.assertEqual(entry["lines"], lines[:3] + ["int value=ADD(2);"] + lines[4:6] + ["int a;int b;"])
        label = _line_hash("")
        self.assertEqual(entry["hashes"][5], label)
        row, = wrap_code([], 200, label)
        self.assertTrue(row.startswith(f'#code-row("{label}",'))

    def test_comments_in_directives_and_directive_like_text(self):
        lines = [
            'const char*s="#";', "int a;", "/* note */ %:define N /* a comment",
            "   continuing here */ 3", '#define TEXT "/*"',
            "int b;", "int c;",
        ]
        self.assertEqual(self.printed(lines)["lines"], [lines[0] + lines[1], *lines[2:5], "int b;int c;"])


if __name__ == "__main__":
    unittest.main()
