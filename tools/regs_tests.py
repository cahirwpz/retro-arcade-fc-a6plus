"""Synthetic unit tests for tools/regs.py."""

from __future__ import annotations

import io
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import regs
from vt369lib.regdb_tests import write_samples


class RegsCommandTests(unittest.TestCase):
    def run_main(self, *args: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = regs.main(list(args))
        return rc, out.getvalue(), err.getvalue()

    def test_generate_check_and_decode(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rdir, idir = Path(tmp) / "regs", Path(tmp) / "inc"
            write_samples(rdir)
            dirs = ("--regs-dir", str(rdir), "--inc-dir", str(idir))
            self.assertEqual(self.run_main(*dirs, "generate")[0], 0)
            self.assertEqual(self.run_main(*dirs, "check")[0], 0)
            (idir / "demo_vid.inc").write_text("; tampered\n", encoding="utf-8")
            rc, _, err = self.run_main(*dirs, "check")
            self.assertEqual(rc, 1)
            self.assertIn("stale generated file", err)
            rc, out, _ = self.run_main(*dirs, "decode", "DEMO_CTRL", "$A3")
            self.assertEqual(rc, 0)
            self.assertIn("DEMO_EN | DEMO_MODE_2 | DEMO_PAGE_MSK=$03", out)

    def test_refusals(self) -> None:
        rc, _, err = self.run_main("--regs-dir", "/nonexistent/regs", "check")
        self.assertEqual(rc, 1)
        self.assertIn("register directory not found", err)
        rc, _, err = self.run_main("decode", "NOPE", "$00")
        self.assertEqual(rc, 1)
        self.assertIn("unknown register name", err)


if __name__ == "__main__":
    unittest.main()
