"""Synthetic unit tests for tools/vt369lib/hwgen.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vt369lib import hwgen, paths
from vt369lib.regdb_tests import write_samples


class HwgenTests(unittest.TestCase):
    def test_generate_and_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            idir = root / paths.INC
            write_samples(root)
            total, written = hwgen.generate_outputs(root)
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
            self.assertEqual(hwgen.check_outputs(root), [])

            # Modifying a generated file triggers stale refusal
            (idir / "demo_vid.inc").write_text("; tampered\n", encoding="utf-8")
            problems = hwgen.check_outputs(root)
            self.assertTrue(any("stale generated file" in p for p in problems))

            # Restore and create an orphaned generated file
            hwgen.generate_outputs(root)
            orphan = idir / "old_orphan.inc"
            orphan.write_text(
                f"{hwgen.GENERATED_PREFIX}old.toml by tools/hwref.py\n",
                encoding="utf-8",
            )
            problems = hwgen.check_outputs(root)
            self.assertTrue(any("orphaned generated file" in p for p in problems))
            orphan.unlink()

            # Hand-written file without generated banner is ignored by orphan check
            (idir / "handwritten.inc").write_text("; hand written\n", encoding="utf-8")
            self.assertEqual(hwgen.check_outputs(root), [])

    def test_repo_hwref_valid_and_fresh(self) -> None:
        self.assertEqual(hwgen.check_outputs(), [])


if __name__ == "__main__":
    unittest.main()
