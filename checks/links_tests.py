"""Tests for links.py on small Markdown files (ported from cramula)."""

import tempfile
import unittest
from pathlib import Path

import links


class LinksTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)
        (self.dir / "b.md").write_text("# Title\n\n## The `.cram` file\n")

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def errors(self, text: str) -> list[str]:
        path = self.dir / "a.md"
        path.write_text(text)
        links._ANCHORS.clear()
        return links.check(path)

    def test_good_links(self) -> None:
        text = (
            "[a](b.md) [b](b.md#the-cram-file) [c](https://x.org/y)\n\n"
            "# Top\n\n[d](#top)\n"
        )
        self.assertEqual(self.errors(text), [])

    def test_missing_file(self) -> None:
        self.assertIn("no such file", self.errors("[a](c.md)\n")[0])

    def test_missing_heading(self) -> None:
        self.assertIn("no such heading", self.errors("[a](b.md#nope)\n")[0])


if __name__ == "__main__":
    unittest.main()
