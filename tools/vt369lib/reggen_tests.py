"""Synthetic unit tests for tools/vt369lib/reggen.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vt369lib import reggen
from vt369lib.regdb_tests import write_samples


class ReggenTests(unittest.TestCase):
    def test_generate_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rdir = Path(tmp) / "regs"
            idir = Path(tmp) / "inc"
            write_samples(rdir)
            total, written = reggen.generate_outputs(rdir, idir)
            self.assertEqual(total, len(written))
            self.assertTrue((idir / "regs" / "demo_vid.inc").is_file())
            self.assertTrue((idir / "regs" / "demo_spu.inc").is_file())
            self.assertTrue((idir / "regs" / "cpu_all.inc").is_file())
            # emit_regs_inc = false must NOT create regs/demo_map.inc or enter cpu_all
            self.assertFalse((idir / "regs" / "demo_map.inc").exists())
            cpu_all = (idir / "regs" / "cpu_all.inc").read_text(encoding="utf-8")
            self.assertIn("DEMO_CTRL", cpu_all)
            self.assertNotIn("MAP_SEL", cpu_all)
            self.assertNotIn("SPU_CTRL", cpu_all)
            # Guarded ca65 headers
            vid_inc = (idir / "demo_vid.inc").read_text(encoding="utf-8")
            self.assertIn(".ifndef __DEMO_VID_INC__", vid_inc)
            self.assertIn('.include "regs/demo_vid.inc"', vid_inc)
            self.assertIn("DEMO_DEFAULT", vid_inc)
            self.assertIn("DEMO_EN | DEMO_MODE_1", vid_inc)
            self.assertIn("DEMO_LINES", vid_inc)
            self.assertIn("DEMO_ROWS * 8", vid_inc)
            self.assertTrue((idir / "demo_spu_defs.inc").is_file())
            map_inc = (idir / "demo_map.inc").read_text(encoding="utf-8")
            self.assertIn("MAP_SEL = $8000", map_inc)
            self.assertNotIn('.include "regs/', map_inc)

            # Freshness check passes
            self.assertEqual(reggen.check_outputs(rdir, idir), [])

            # Modifying a generated file triggers stale refusal
            (idir / "demo_vid.inc").write_text("; tampered\n", encoding="utf-8")
            problems = reggen.check_outputs(rdir, idir)
            self.assertTrue(any("stale generated file" in p for p in problems))

            # Restore and create an orphaned generated file
            reggen.generate_outputs(rdir, idir)
            orphan = idir / "old_orphan.inc"
            orphan.write_text(
                f"{reggen.GENERATED_PREFIX}old.toml by tools/regs.py\n",
                encoding="utf-8",
            )
            problems = reggen.check_outputs(rdir, idir)
            self.assertTrue(any("orphaned generated file" in p for p in problems))
            orphan.unlink()

            # Hand-written file without generated banner is ignored by orphan check
            (idir / "handwritten.inc").write_text("; hand written\n", encoding="utf-8")
            self.assertEqual(reggen.check_outputs(rdir, idir), [])

    def test_repo_regs_valid_and_fresh(self) -> None:
        self.assertEqual(reggen.check_outputs(), [])


if __name__ == "__main__":
    unittest.main()
