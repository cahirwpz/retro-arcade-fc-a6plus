"""Synthetic unit tests for tools/vt369lib/regdb.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vt369lib import regdb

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


def write_samples(root: Path) -> None:
    """Write one register file per kind: main CPU, without addresses, and SPU."""
    rdir = root / regdb.REGS_DIR
    rdir.mkdir(parents=True)
    (rdir / "demo_vid.toml").write_text(SAMPLE_CPU_TOML, encoding="utf-8")
    (rdir / "demo_map.toml").write_text(SAMPLE_NO_REGS_TOML, encoding="utf-8")
    (rdir / "demo_spu.toml").write_text(SAMPLE_SPU_TOML, encoding="utf-8")


class RegdbTests(unittest.TestCase):
    def test_decode_and_groups(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            write_samples(Path(tmp))

            # Bitmask decoding across buses, shared fields, whole-byte modes & unknown
            db = regdb.load_all(Path(tmp) / regdb.REGS_DIR)
            self.assertEqual(
                regdb.decode_value(db, "cpu", 0x2010, 0x95),
                "DEMO_EN | DEMO_MODE_1 | DEMO_PAGE_MSK=$05",
            )
            self.assertEqual(
                regdb.decode_value(db, "cpu", 0x2010, 0x40),
                "DEMO_MODE_0 | unk=$40",
            )
            self.assertEqual(
                regdb.decode_value(db, "cpu", 0x2011, 0x03),
                "PORT_IRQ | PORT_EN",
            )
            self.assertEqual(regdb.decode_value(db, "cpu", 0x2011, 0x00), "0")
            self.assertEqual(regdb.decode_value(db, "cpu", 0x2012, 0x0D), "DEMO_RUN")
            self.assertIsNone(regdb.decode_value(db, "cpu", 0x2012, 0x55))
            self.assertEqual(
                regdb.decode_value(db, "spu", 0x2010, 0x98),
                "SPU_DEC_EN | SPU_PAGE_MSK=$18",
            )

            # Group extraction
            groups = regdb.reg_groups(db)
            self.assertEqual(groups["video"], ((0x2010,), (0x2010, 0x2011), False))
            self.assertEqual(groups["spu"], ((0x2010,), (0x2010,), True))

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
                _, errors = regdb.load_all_with_errors(rdir)
                self.assertTrue(
                    any(needle in err for err in errors),
                    f"expected {needle!r} in {errors}",
                )

    def test_expression_syntax(self) -> None:
        for expr in ("A | B", "1 << A", "(A + 1) * 2 - B", "A & 3 >> 1"):
            with self.subTest(expr=expr):
                regdb._check_expr(expr, {"A", "B"})
        for expr in ("A |", "C", "1.5", "'x'", "True", "-1", "A ** 2", "f(A)"):
            with self.subTest(expr=expr), self.assertRaises(ValueError):
                regdb._check_expr(expr, {"A", "B"})

    def test_bare_register_addresses_are_hex(self) -> None:
        db = regdb.RegDatabase((), {}, {}, {})
        for spec in ("4103", "$4103", "0x4103"):
            with self.subTest(spec=spec):
                self.assertEqual(regdb.parse_reg_spec(db, spec), (0x4103, None))
        for spec in ("NOPE", "", "12345"):
            with self.subTest(spec=spec), self.assertRaises(ValueError):
                regdb.parse_reg_spec(db, spec)


if __name__ == "__main__":
    unittest.main()
