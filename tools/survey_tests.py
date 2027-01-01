"""Tests of the survey views on synthetic code."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import survey
from vt369lib import hwdb
from vt369lib.regscan_tests import asm, pad

HW = hwdb.load()
CTRL, GO, EXT, LOW = (
    HW.regs[name]["addr"]
    for name in ("VT_DMA_CTRL", "OAMDMA", "VT_DMA_EXT", "VT_DMA_SRC_LO")
)
CODE = asm(
    (0xA9, 1), (0x8D, CTRL), (0xA9, 2), (0x8D, GO), (0xA9, 3), (0x8D, GO), (0x60,)
)


class ViewTests(unittest.TestCase):
    def texts(self, code: bytes, view: str, *regs: int, **more) -> dict[str, list]:
        hits = survey.survey(HW, pad(code), view, regs=set(regs), **more)
        return {key: [text for text, _ in found] for key, found in hits.items()}

    def test_values_tuples_and_sequence(self) -> None:
        values = self.texts(CODE, "values", CTRL, GO)
        self.assertEqual(values["OAMDMA"], ["$02", "$03"])
        self.assertEqual(values["VT_DMA_CTRL"], ["$01 VT_DMA_LEN_256 | VT_DMA_VRAM"])
        tuples = self.texts(CODE, "tuples", CTRL, GO)
        self.assertEqual(tuples, {"none": ["OAMDMA=$03 VT_DMA_CTRL=$01"]})
        order = self.texts(CODE, "sequence", CTRL, GO)
        self.assertEqual(order, {"none": ["VT_DMA_CTRL=$01 OAMDMA=$02 OAMDMA=$03"]})

    def test_masks(self) -> None:
        code = asm((0xAD, CTRL), (0x29, 0xFE), (0x8D, CTRL), (0x60,))
        self.assertEqual(self.texts(code, "masks"), {"VT_DMA_CTRL": ["&FE"]})

    def test_modules_need_three_registers(self) -> None:
        code = asm((0x8D, CTRL), (0x8D, EXT), (0x8D, LOW), (0x60,), swap="d6_d7")
        names = ["VT_DMA_CTRL", "VT_DMA_EXT", "VT_DMA_SRC_LO"]
        found = self.texts(code, "modules", swap="d6_d7")
        self.assertEqual(found, {"vt_dma": names})
        self.assertEqual(self.texts(CODE, "modules"), {})

    def test_unlisted_needs_two_listed_neighbours(self) -> None:
        gap = next(a for a in range(CTRL, CTRL + 0x40) if a not in HW.on_bus("cpu"))
        code = asm((0x8D, CTRL), (0x8D, gap), (0x8D, GO), (0x60,))
        self.assertEqual(self.texts(code, "unlisted"), {f"${gap:04X}": ["dyn"]})
        code = asm((0x8D, CTRL), (0x8D, gap), (0x8D, gap + 1), (0x60,))
        self.assertEqual(self.texts(code, "unlisted"), {})

    def test_command(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with (
            tempfile.TemporaryDirectory() as temp,
            contextlib.redirect_stdout(out),
            contextlib.redirect_stderr(err),
        ):
            dump = Path(temp) / "new.bin"
            dump.write_bytes(pad(CODE))
            args = [str(dump), "--view", "values", "--module", "vt_dma"]
            self.assertEqual(survey.main([*args, "--reg", "OAMDMA"]), 0)
            self.assertEqual(survey.main([*args, "--spu"]), 1)
        self.assertRegex(out.getvalue(), r"VT_DMA_CTRL\n +1 0x0\d+ \$01 VT_DMA")
        self.assertIn("assuming no opcode swap", err.getvalue())
        self.assertIn("cannot mix", err.getvalue())


if __name__ == "__main__":
    unittest.main()
