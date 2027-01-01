"""Synthetic unit tests for tools/regscan.py and the block views of consoles.py."""

from __future__ import annotations

import io
import sys
import unittest
from contextlib import redirect_stderr
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consoles
import opcodes
import regs as regdb
import regscan

DB = regdb.load_all()
CPU_CTRL = DB.by_name["VT_CPU_CTRL"].addr
PRG_CTRL = DB.by_name["VT_PRG_CTRL"].addr
UART_STAT = DB.by_name["VT_UART_STAT"].addr
DMA_CTRL = DB.by_name["VT_DMA_CTRL"].addr
DMA_GO = DB.by_name["OAMDMA"].addr
ADPCM_HI = DB.by_name["SPU_ADPCM_ADDR_HI"].addr
ADPCM_LO = DB.by_name["SPU_ADPCM_ADDR_LO"].addr


def asm(*parts: tuple[int, ...], swap: str = "none") -> bytes:
    """Encode (opcode, operand) pairs; operands above $FF or stores take two bytes."""
    out = bytearray()
    for op, *rest in parts:
        out.append(opcodes.swap_opcode(op, swap))
        if rest:
            out += rest[0].to_bytes(opcodes.length(op) - 1, "little")
    return bytes(out)


def pad(code: bytes) -> bytes:
    return b"\xff" * 16 + code + b"\xff" * 16


class WalkTests(unittest.TestCase):
    def scan(self, code: bytes, *addrs: int, **kwargs) -> list[regscan.Block]:
        return regscan.scan_blocks(pad(code), [(a, a) for a in addrs], **kwargs)

    def test_tracks_immediates_and_forgets_them_after_a_call(self) -> None:
        code = asm(
            (0xA9, 0xC0),
            (0x8D, CPU_CTRL),
            (0x20, 0x8000),
            (0x8D, PRG_CTRL),
            (0x60,),
        )
        (block,) = self.scan(code, CPU_CTRL, PRG_CTRL)
        self.assertEqual([a.text() for a in block.accesses], ["$C0", "dyn"])

    def test_read_modify_write_and_poll(self) -> None:
        code = asm(
            (0xAD, CPU_CTRL),
            (0x29, 0xFE),
            (0x09, 0x20),
            (0x8D, CPU_CTRL),
            (0xAD, UART_STAT),
            (0x29, 0x02),
            (0xF0, 0xF9),
        )
        (block,) = self.scan(code, CPU_CTRL, UART_STAT)
        self.assertEqual(
            [(a.kind, a.text()) for a in block.accesses],
            [("M", "&FE |20"), ("P", "&02 beq loop")],
        )

    def test_bit_and_sign_polls(self) -> None:
        code = asm((0x2C, UART_STAT), (0x30, 0x04))
        (block,) = self.scan(code, UART_STAT, min_distinct=1)
        self.assertEqual(block.accesses[0].text(), "bit bmi")
        code = asm((0xAD, UART_STAT), (0x10, 0xFB))
        (block,) = self.scan(code, UART_STAT, min_distinct=1)
        self.assertEqual(block.accesses[0].text(), "bpl loop")

    def test_poll_needs_live_flags_and_a_tight_loop(self) -> None:
        # A backward branch that skips the read is not a polling loop.
        code = asm((0xAD, UART_STAT), (0x29, 0x02), (0xF0, 0x80))
        (block,) = self.scan(code, UART_STAT, min_distinct=1)
        self.assertEqual(block.accesses[0].text(), "&02 beq")
        # INX replaces the flags, so the branch does not test the register.
        code = asm((0xAD, UART_STAT), (0x29, 0x02), (0xE8,), (0xF0, 0xF8))
        (block,) = self.scan(code, UART_STAT, min_distinct=1)
        self.assertEqual(block.accesses[0].kind, "R")

    def test_block_ends_at_a_branch(self) -> None:
        code = asm((0xA9, 1), (0x8D, CPU_CTRL), (0xD0, 2), (0xA9, 2), (0x8D, PRG_CTRL))
        self.assertEqual(self.scan(code, CPU_CTRL, PRG_CTRL), [])

    def test_mixed_encodings_are_labelled(self) -> None:
        setup = ((0xA0, 1), (0x8C, CPU_CTRL), (0xA0, 2), (0x8C, PRG_CTRL), (0x60,))
        data = asm(*setup, swap="d6_d7") + b"\xff" * 8 + asm(*setup)
        blocks = self.scan(data, CPU_CTRL, PRG_CTRL, swaps=("d6_d7", "none"))
        self.assertEqual([b.encoding for b in blocks], ["d6_d7", "none"])
        self.assertEqual([a.value for a in blocks[0].accesses], [1, 2])

    def test_spu_opcodes_keep_the_decoder_aligned(self) -> None:
        phx = next(k for k, v in opcodes.SPU_OPCODES.items() if v[1] == "spu_phx")
        code = asm((0xA9, 0x98), (0x8D, ADPCM_HI)) + bytes([phx])
        code += asm((0xA9, 0x08), (0x8D, ADPCM_LO), (0x60,))
        (block,) = self.scan(code, ADPCM_HI, ADPCM_LO, spu=True)
        self.assertEqual([a.value for a in block.accesses], [0x98, 0x08])
        self.assertEqual(self.scan(code, ADPCM_HI, ADPCM_LO), [])


class ViewTests(unittest.TestCase):
    def test_tuples_keep_the_last_value_and_sequence_keeps_the_order(self) -> None:
        code = pad(
            asm(
                (0xA9, 1),
                (0x8D, DMA_CTRL),
                (0xA9, 2),
                (0x8D, DMA_GO),
                (0xA9, 3),
                (0x8D, DMA_GO),
                (0x60,),
            )
        )
        regs = (DMA_CTRL, DMA_GO)
        tuples = consoles.survey_blocks(code, "tuples", regs=regs)["none"]
        self.assertEqual(list(tuples), ["OAMDMA=$03 VT_DMA_CTRL=$01"])
        order = consoles.survey_blocks(code, "sequence", regs=regs)["none"]
        self.assertEqual(list(order), ["VT_DMA_CTRL=$01 OAMDMA=$02 OAMDMA=$03"])

    def test_unlisted_needs_two_listed_neighbours(self) -> None:
        listed = {r.addr for m in DB.modules for r in m.regs}
        unknown = next(a for a in range(CPU_CTRL, CPU_CTRL + 0x100) if a not in listed)
        near = asm((0x8D, CPU_CTRL), (0x8D, unknown), (0x8D, PRG_CTRL), (0x60,))
        found = consoles.survey_blocks(pad(near), "unlisted")
        self.assertEqual(list(found), [f"${unknown:04X}"])
        alone = asm((0x8D, CPU_CTRL), (0x8D, unknown), (0x60,))
        self.assertEqual(consoles.survey_blocks(pad(alone), "unlisted"), {})

    def test_io_pages_come_from_the_register_files(self) -> None:
        for bus in ("cpu", "spu"):
            pages = {lo >> 8 for lo, _ in consoles._io_pages(bus)}
            want = {
                r.addr >> 8
                for m in DB.modules
                if m.bus == bus and m.emit_regs_inc
                for r in m.regs
            }
            self.assertEqual(pages, want)

    def test_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown view"):
            consoles.survey_blocks(b"", "nope", regs=(CPU_CTRL,))
        with self.assertRaisesRegex(ValueError, "at least one register"):
            consoles.survey_blocks(b"", "masks")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            consoles.main(["regs", "roms", "--view", "nope"])


if __name__ == "__main__":
    unittest.main()
