"""Tests for regnames.py."""

import tempfile
import unittest
from pathlib import Path

import regnames

from vt369lib import memmap, paths, regdb

OTHER = {
    (0x2000, 0x2000): "PPUCTRL",
    (0x411C, 0x411C): "VT_CPU_CTRL",
    (0x411F, 0x411F): "VT_XIP_BUS_CTRL",
    (0x5000, 0x53FF): "VT_WIN_CGRAM",
    (0x5000, 0x5000): "VT_WIN_CGRAM",
    (0x6000, 0x7FFF): "VT_WRAM",
}
NAMES = ({(0x2000, 0x2FFF): "PPU_NTRAM"}, OTHER)


class RegnamesTests(unittest.TestCase):
    def run_check(self, text: str, name: str = "page.md") -> list[str]:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / name
            path.write_text(text, encoding="utf-8")
            return [e.split(": ", 1)[1] for e in regnames.check(path, NAMES)]

    def test_flags_addresses_in_prose_code_and_tables(self) -> None:
        want = ["address: $411C: use VT_CPU_CTRL"]
        self.assertEqual(self.run_check("Write $411C.\n"), want)
        self.assertEqual(self.run_check("Write `$411C=$A1`.\n"), want)
        self.assertEqual(
            self.run_check("| A |\n| --- |\n| `$411c` |\n")[0][-11:], "VT_CPU_CTRL"
        )

    def test_reports_the_source_line(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "page.md"
            path.write_text("# T\n\nOne\n`$411C` two\n", encoding="utf-8")
            self.assertIn("page.md:4:", regnames.check(path, NAMES)[0])

    def test_allows_names_windows_ppu_space_and_code_blocks(self) -> None:
        for text in (
            "Write `VT_CPU_CTRL`.\n",
            "ROM sits at `$6000`.\n",
            "RAM ends at `$4119–$5000`.\n",
            "Copy to PPU `$2000`.\n",
            "```\nsta $411C\n```\n",
            "`VT_BASE` is `$0040`.\n",
        ):
            with self.subTest(text=text):
                self.assertEqual(self.run_check(text), [])

    def test_register_ranges_belong_in_the_memory_map(self) -> None:
        text = "See `$411C–$411F`.\n"
        self.assertEqual(
            self.run_check(text),
            ["address: $411C–$411F: use VT_CPU_CTRL to VT_XIP_BUS_CTRL"],
        )
        self.assertEqual(self.run_check(text, regnames.ADDRESS_MAP), [])
        self.assertEqual(len(self.run_check("`$411C`\n", regnames.ADDRESS_MAP)), 1)

    def test_regions_are_named_by_range_and_windows_by_start(self) -> None:
        for text, name in (
            ("`$6000–$7FFF`\n", "VT_WRAM"),
            ("`$5000–$53FF`\n", "VT_WIN_CGRAM"),
            ("`$5000`\n", "VT_WIN_CGRAM"),
            ("PPU `$2000–$2FFF`\n", "PPU_NTRAM"),
        ):
            with self.subTest(text=text):
                self.assertTrue(self.run_check(text)[0].endswith(f"use {name}"))
        self.assertEqual(self.run_check("`$6000–$7FFF`\n", regnames.ADDRESS_MAP), [])

    def test_names_come_from_regs(self) -> None:
        db = regdb.load_all()
        memory, errors = memmap.load(paths.REPO_ROOT)
        self.assertEqual(errors, [])
        ppu, other = regnames.address_names(db, memory)
        reg = db.by_name["VT_CPU_CTRL"]
        self.assertEqual(other[reg.addr, reg.addr], reg.name)
        port = db.by_name["MMC3_BANK_SEL"].addr
        self.assertNotIn((port, port), other)
        for region in memory.regions:
            names = ppu if region.bus == "ppu" else other
            self.assertIn(region.name, names[region.start, region.end])


if __name__ == "__main__":
    unittest.main()
