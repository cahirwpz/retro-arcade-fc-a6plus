"""Synthetic unit tests for tools/memmap.py and its use by regs.py."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import memmap
import regs


def region(name: str, bus: str, start: int, end: int, extra: str = "") -> str:
    return (
        f'[region.{name}]\nbus = "{bus}"\nstart = {start:#x}\nend = {end:#x}\n'
        f'kind = "ram"\ndesc = "r"\nevidence = "nes"\n{extra}\n'
    )


SPU = region("SPU_SHARED_RAM", "spu", 0x1800, 0x1FFF)
CPU = region("VT_SPU_RAM", "cpu", 0x4800, 0x4FFF, 'mirror = "SPU_SHARED_RAM"')
REGISTERS = (
    '[region.IO]\nbus = "cpu"\nstart = 0x4100\nend = 0x41ff\nkind = "registers"\n'
    'desc = "io"\nevidence = "dump"\nproof = ["R16"]\nnote = "partly"\n'
)
MODULE = (
    'schema_version = 2\nmodule = "demo"\n[reg.DEMO]\naddr = {addr:#x}\n'
    'access = "W"\nevidence = "nes"\ndesc = "d"\n'
)
PAGE = "# Map\n\n" + "".join(
    memmap._MARKER.format(edge=edge, bus=bus) + "\n"
    for bus in memmap.BUSES
    for edge in ("begin", "end")
)


class MemmapTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for sub in ("regs", "docs", "disasm/vt369", "src/inc"):
            (self.root / sub).mkdir(parents=True)
        (self.root / "disasm/vt369/spu_ram.inc").write_text("SROM_X = $18A4 ; x\n")

    def load(self, *parts: str) -> tuple[memmap.MemoryMap, list[str]]:
        text = "schema_version = 2\n" + "\n".join(parts)
        (self.root / "regs" / memmap.SOURCE).write_text(text)
        return memmap.load(self.root)

    def test_no_file_means_no_outputs(self) -> None:
        self.assertEqual(memmap.load(self.root), (memmap.MemoryMap(), []))

    def test_host_names_follow_the_spu_side(self) -> None:
        host = (
            '[host]\nHOST_X = { of = "SROM_X", desc = "x" }\n'
            'HOST_Y = { spu = 0x1ff8, desc = "y" }\n'
        )
        memory, errors = self.load(SPU, CPU, host)
        self.assertEqual(errors, [])
        self.assertEqual([s.addr for s in memory.hosts], [0x48A4, 0x4FF8])
        text = memmap.render_headers(memory, "; ")["memory.inc"]
        self.assertRegex(text, r"HOST_X\s+= \$48A4 ; x")
        self.assertRegex(text, r"VT_SPU_RAM_END\s+= \$4FFF")

    def test_refusals(self) -> None:
        big = region("BIG", "cpu", 0x4000, 0x4FFF)
        cases = {
            "overlaps": (region("LOW", "cpu", 0x4000, 0x4800), SPU, CPU),
            "size differs": (
                region("SPU_SHARED_RAM", "spu", 0x1800, 0x18FF),
                CPU,
            ),
            "must be on another bus": (CPU,),
            "not inside part_of": (
                big,
                region("PART", "cpu", 0x5000, 0x50FF, 'part_of = "BIG"'),
            ),
            "unexpected key 'oops'": (region("A", "cpu", 0, 1, "oops = 1"),),
            "invalid range": (region("A", "cpu", 2, 1),),
            "invalid bus": (region("A", "dma", 0, 1),),
            "known 'of' label": (SPU, CPU, '[host]\nH = { of = "NO", desc = "" }'),
            "outside SPU_SHARED_RAM": (
                *(SPU, CPU),
                '[host]\nH = { spu = 0x10, desc = "" }',
            ),
            "known 'label'": ('[entry]\nE = { label = "no", desc = "" }',),
        }
        for want, parts in cases.items():
            with self.subTest(want=want):
                _, errors = self.load(*parts)
                self.assertIn(want, "\n".join(errors))

    def _tree(self, addr: int = 0x4100) -> tuple[Path, Path]:
        self.load(REGISTERS)
        (self.root / "regs/demo.toml").write_text(MODULE.format(addr=addr))
        (self.root / "docs/memory-map.md").write_text(PAGE)
        return self.root / "regs", self.root / "src/inc"

    def test_check_catches_edits_to_the_page_and_the_header(self) -> None:
        dirs = self._tree()
        self.assertTrue(regs.check_outputs(*dirs))
        regs.generate_outputs(*dirs)
        self.assertEqual(regs.check_outputs(*dirs), [])
        row = "| `$4100–$41FF` | `IO` | Io | Dump; R16; partly |"
        for name in ("docs/memory-map.md", "src/inc/memory.inc"):
            with self.subTest(name=name):
                path = self.root / name
                good = path.read_text()
                if name.endswith(".md"):
                    self.assertIn(row, good)
                path.write_text(good.replace("41FF", "42FF"))
                self.assertIn("stale generated file", regs.check_outputs(*dirs)[0])
                path.write_text(good)

    def test_registers_must_sit_in_a_register_region(self) -> None:
        dirs = self._tree(addr=0x4300)
        self.assertIn("holds DEMO ($4300)", regs.check_outputs(*dirs)[0])
        with self.assertRaisesRegex(ValueError, "invalid memory map"):
            regs.generate_outputs(*dirs)

    def test_page_needs_its_markers(self) -> None:
        dirs = self._tree()
        (self.root / "docs/memory-map.md").write_text("# Map\n")
        self.assertIn("markers", regs.check_outputs(*dirs)[0])


if __name__ == "__main__":
    unittest.main()
