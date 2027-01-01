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

SAMPLE_CPU_TOML = """\
schema_version = 2
module = "demo_vid"
bus = "cpu"
header = ["Demo video definitions."]

[shared_fields.port_bits]
title = "Shared port bits"
fields = [
  { mask = 0b0000_0001, name = "PORT_EN", desc = "enable" },
  { mask = 0b0000_0010, name = "PORT_IRQ", desc = "irq" },
]

[reg.DEMO_CTRL]
addr = 0x2010
access = "W"
evidence = "observed"
proof = ["R27"]
groups = ["video"]
desc = "demo video control"
fields = [
  { mask = 0b1000_0000, name = "DEMO_EN", desc = "enable demo" },
  { mask = 0b0011_0000, mask_name = "DEMO_MODE_MSK", desc = "mode bits", values = [
    { name = "DEMO_MODE_0", value = 0b0000_0000, desc = "mode 0" },
    { name = "DEMO_MODE_1", value = 0b0001_0000, desc = "mode 1" },
    { name = "DEMO_MODE_2", value = 0b0010_0000, desc = "mode 2" },
  ] },
  { mask = 0b0000_0111, mask_name = "DEMO_PAGE_MSK", desc = "page bits" },
]
presets = [
  { name = "DEMO_DEFAULT", expr = ["DEMO_EN", "DEMO_MODE_1"], desc = "default setup" },
]

[reg.DEMO_PORT0]
addr = 0x2011
access = "RW"
evidence = "dump"
proof = ["R16"]
context_groups = ["video"]
use_fields = ["port_bits"]
desc = "demo shared port 0"

[reg.DEMO_MODE_BYTE]
addr = 0x2012
access = "W"
evidence = "observed"
proof = ["R27"]
desc = "whole-byte mode register"
fields = [
  { mask = 0xFF, format = "hex8", values = [
    { name = "DEMO_RUN", value = 0x0D, desc = "run" },
    { name = "DEMO_STOP", value = 0x00, desc = "stop" },
  ] },
]

[[sections]]
title = "Demo memory windows"
consts = [
  { name = "DEMO_WIN", value = 0x3000, format = "hex16", desc = "window" },
  { name = "DEMO_ROWS", value = 30, format = "dec" },
  { name = "DEMO_LINES", expr = "DEMO_ROWS * 8", desc = "240 lines" },
]
"""

SAMPLE_NO_REGS_TOML = """\
schema_version = 2
module = "demo_map"
bus = "cpu"
emit_regs_inc = false
header = ["Mapper write ports excluded from da65 ASMINC."]

[reg.MAP_SEL]
addr = 0x8000
access = "W"
evidence = "nes"
desc = "bank select"
fields = [
  { mask = 0b1000_0000, name = "MAP_INV", desc = "invert" },
]
"""

SAMPLE_SPU_TOML = """\
schema_version = 2
module = "demo_spu"
bus = "spu"
inc_name = "demo_spu_defs"
header = ["Demo SPU definitions."]

[reg.SPU_CTRL]
addr = 0x2010
access = "W"
evidence = "observed"
proof = ["R27"]
groups = ["spu"]
desc = "same $2010 addr on isolated SPU bus"
fields = [
  { mask = 0b1000_0000, name = "SPU_DEC_EN", desc = "decoder enable" },
  { mask = 0b0001_1111, mask_name = "SPU_PAGE_MSK", desc = "ram page" },
]
"""


class RegsToolTests(unittest.TestCase):
    def test_generate_check_decode_and_groups(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            rdir = root / "regs"
            idir = root / "inc"
            rdir.mkdir()
            (rdir / "demo_vid.toml").write_text(SAMPLE_CPU_TOML, encoding="utf-8")
            (rdir / "demo_map.toml").write_text(SAMPLE_NO_REGS_TOML, encoding="utf-8")
            (rdir / "demo_spu.toml").write_text(SAMPLE_SPU_TOML, encoding="utf-8")

            # Generate and check freshness
            out = io.StringIO()
            with redirect_stdout(out):
                rc = regs.main(
                    ["--regs-dir", str(rdir), "--inc-dir", str(idir), "generate"]
                )
            self.assertEqual(rc, 0)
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
            self.assertEqual(regs.check_outputs(rdir, idir), [])

            # Modifying a generated file triggers stale refusal
            (idir / "demo_vid.inc").write_text("; tampered\n", encoding="utf-8")
            problems = regs.check_outputs(rdir, idir)
            self.assertTrue(any("stale generated file" in p for p in problems))

            # Restore and create an orphaned generated file
            regs.generate_outputs(rdir, idir)
            orphan = idir / "old_orphan.inc"
            orphan.write_text(
                f"{regs.GENERATED_PREFIX}old.toml by tools/regs.py\n",
                encoding="utf-8",
            )
            problems = regs.check_outputs(rdir, idir)
            self.assertTrue(any("orphaned generated file" in p for p in problems))
            orphan.unlink()

            # Hand-written file without generated banner is ignored by orphan check
            (idir / "handwritten.inc").write_text("; hand written\n", encoding="utf-8")
            self.assertEqual(regs.check_outputs(rdir, idir), [])

            # Bitmask decoding across buses, shared fields, whole-byte modes & unknown
            db = regs.load_all(rdir)
            self.assertEqual(
                regs.decode_value(db, "cpu", 0x2010, 0x95),
                "DEMO_EN | DEMO_MODE_1 | DEMO_PAGE_MSK=$05",
            )
            self.assertEqual(
                regs.decode_value(db, "cpu", 0x2010, 0x40),
                "DEMO_MODE_0 | unk=$40",
            )
            self.assertEqual(
                regs.decode_value(db, "cpu", 0x2011, 0x03),
                "PORT_IRQ | PORT_EN",
            )
            self.assertEqual(regs.decode_value(db, "cpu", 0x2011, 0x00), "0")
            self.assertEqual(regs.decode_value(db, "cpu", 0x2012, 0x0D), "DEMO_RUN")
            self.assertIsNone(regs.decode_value(db, "cpu", 0x2012, 0x55))
            self.assertEqual(
                regs.decode_value(db, "spu", 0x2010, 0x98),
                "SPU_DEC_EN | SPU_PAGE_MSK=$18",
            )

            # Group extraction
            groups = regs.reg_groups(db)
            self.assertEqual(groups["video"], ((0x2010,), (0x2010, 0x2011), False))
            self.assertEqual(groups["spu"], ((0x2010,), (0x2010,), True))

            # CLI decode subcommand
            out = io.StringIO()
            with redirect_stdout(out):
                rc = regs.main(["--regs-dir", str(rdir), "decode", "DEMO_CTRL", "$A3"])
            self.assertEqual(rc, 0)
            self.assertIn("DEMO_EN | DEMO_MODE_2 | DEMO_PAGE_MSK=$03", out.getvalue())

    def test_refusals(self) -> None:
        def _reg_toml(
            mod: str,
            name: str,
            addr: int,
            extra: str = "",
            *,
            access: str = "W",
            evidence: str = "nes",
        ) -> str:
            return (
                f'schema_version = 2\nmodule = "{mod}"\n'
                f"[reg.{name}]\naddr = {addr:#x}\n"
                f'access = "{access}"\nevidence = "{evidence}"\ndesc = "r"\n'
                f"{extra}"
            )

        bad_cases: list[tuple[str, dict[str, str], str]] = [
            (
                "overlapping_masks",
                {
                    "bad.toml": _reg_toml(
                        "bad",
                        "R0",
                        0x2000,
                        (
                            'fields = [{ mask = 3, name = "A" }, '
                            '{ mask = 2, name = "B" }]\n'
                        ),
                    )
                },
                "overlaps earlier bits",
            ),
            (
                "value_outside_mask",
                {
                    "bad.toml": _reg_toml(
                        "bad",
                        "R0",
                        0x2000,
                        (
                            "fields = [{ mask = 3, "
                            'values = [{ name = "V", value = 4 }] }]\n'
                        ),
                    )
                },
                "bits outside mask",
            ),
            (
                "duplicate_addr_same_bus",
                {
                    "a.toml": _reg_toml("a", "R_A", 0x4100),
                    "b.toml": _reg_toml("b", "R_B", 0x4100),
                },
                "duplicate address $4100",
            ),
            (
                "duplicate_symbol_same_bus",
                {
                    "a.toml": _reg_toml(
                        "a", "R_A", 0x4100, 'fields = [{ mask = 1, name = "DUP" }]\n'
                    ),
                    "b.toml": _reg_toml(
                        "b", "R_B", 0x4101, 'fields = [{ mask = 1, name = "DUP" }]\n'
                    ),
                },
                "duplicate symbol 'DUP'",
            ),
            (
                "unknown_preset_symbol",
                {
                    "bad.toml": _reg_toml(
                        "bad",
                        "R0",
                        0x2000,
                        'presets = [{ name = "P", expr = ["NOPE"] }]\n',
                    )
                },
                "unknown symbol 'NOPE'",
            ),
            (
                "bad_access_and_evidence",
                {
                    "bad.toml": _reg_toml(
                        "bad", "R0", 0x2000, access="BOGUS", evidence="guess"
                    )
                },
                "invalid access",
            ),
            (
                "unknown_shared_field",
                {
                    "bad.toml": _reg_toml(
                        "bad", "R0", 0x2000, 'use_fields = ["missing"]\n'
                    )
                },
                "unknown shared field",
            ),
        ]

        for label, files, needle in bad_cases:
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                rdir = Path(tmp)
                for fname, content in files.items():
                    (rdir / fname).write_text(content, encoding="utf-8")
                _, errors = regs.load_all_with_errors(rdir)
                self.assertTrue(
                    any(needle in err for err in errors),
                    f"expected {needle!r} in {errors}",
                )

        # CLI check returns 1 on bad directory
        err = io.StringIO()
        with redirect_stderr(err):
            rc = regs.main(["--regs-dir", "/nonexistent/regs", "check"])
        self.assertEqual(rc, 1)

    def test_expression_syntax(self) -> None:
        for expr in ("A | B", "1 << A", "(A + 1) * 2 - B", "A & 3 >> 1"):
            with self.subTest(expr=expr):
                regs._check_expr(expr, {"A", "B"})
        for expr in ("A |", "C", "1.5", "'x'", "True", "-1", "A ** 2", "f(A)"):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                regs._check_expr(expr, {"A", "B"})

    def test_bare_register_addresses_are_hex(self) -> None:
        db = regs.RegDatabase((), {}, {}, {})
        for spec in ("4103", "$4103", "0x4103"):
            with self.subTest(spec=spec):
                self.assertEqual(regs.parse_reg_spec(db, spec), (0x4103, None))
        for spec in ("NOPE", "", "12345"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                regs.parse_reg_spec(db, spec)

    def test_repo_regs_valid_and_fresh(self) -> None:
        self.assertEqual(regs.check_outputs(), [])


if __name__ == "__main__":
    unittest.main()
