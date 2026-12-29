"""Tests for pins.py on small Makefiles, scripts and requirement lists."""

import tempfile
import unittest
from pathlib import Path

import pins


class PinsTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name)

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def makefile(self, text: str, name: str = "Makefile") -> list[str]:
        path = self.dir / name
        path.write_text(text)
        return pins.check_script(path)

    def test_commit_or_sha256(self) -> None:
        commit = "https://x.org/archive/" + "a" * 40 + ".tar.gz"
        self.assertEqual(self.makefile(f"A := {commit}\n"), [])
        zipped = "B := https://x.org/v1/b.zip \\\n  " + "b" * 64 + "\n"
        self.assertEqual(self.makefile(zipped), [])

    def test_sha256_on_next_line(self) -> None:
        script = "url=https://x.org/v1/b.zip\nsha256=" + "c" * 64 + "\n"
        self.assertEqual(self.makefile(script, "b.sh"), [])
        late = "url=https://x.org/v1/b.zip\nx=1\nsha256=" + "c" * 64 + "\n"
        self.assertEqual(len(self.makefile(late, "b.sh")), 1)

    def test_commit_on_next_line(self) -> None:
        script = "repo=https://x.org/b.git\ncommit=" + "d" * 40 + "\n"
        self.assertEqual(self.makefile(script, "b.sh"), [])

    def test_unpinned_url(self) -> None:
        errors = self.makefile("A := https://x.org/archive/main.tar.gz\n")
        self.assertIn("no commit or SHA-256", errors[0])

    def test_comment_is_skipped(self) -> None:
        self.assertEqual(self.makefile("# See https://x.org/main\n"), [])

    def test_requirements(self) -> None:
        path = self.dir / "requirements.txt"
        path.write_text("# comment\na==1.0\nb>=2\nc\n")
        errors = pins.check_requirements(path)
        self.assertEqual([e.split(": ")[2] for e in errors], ["b>=2", "c"])


if __name__ == "__main__":
    unittest.main()
