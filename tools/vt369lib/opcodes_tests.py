"""Unit tests for opcode tables, decoding and bit swaps."""

import unittest

from vt369lib import opcodes

SWAPS = ("none", "d1_d4", "d5_d6", "d6_d7_d1_d2")


class SwapOpcodeTests(unittest.TestCase):
    def test_swaps_are_involutions(self) -> None:
        for swap in SWAPS:
            for op in range(256):
                swapped = opcodes.swap_opcode(op, swap)
                self.assertEqual(opcodes.swap_opcode(swapped, swap), op)

    def test_known_bit_swaps(self) -> None:
        self.assertEqual(opcodes.swap_opcode(0xA9, "d5_d6"), 0xC9)
        self.assertEqual(opcodes.swap_opcode(0x8D, "d6_d7_d1_d2"), 0x4B)
        self.assertEqual(opcodes.swap_opcode(0xA9, "d6_d7_d1_d2"), 0x69)

    def test_rejects_unknown_swap(self) -> None:
        for name in ("bogus_swap", "d1_d8", "d1", "unknown"):
            with self.assertRaisesRegex(ValueError, "does not look like"):
                opcodes.swap_opcode(0x8D, name)


class DecoderTests(unittest.TestCase):
    def test_reads_the_instruction_set_from_da65(self) -> None:
        known = opcodes.documented()
        self.assertEqual(len(known), 151)
        self.assertEqual(opcodes.length(0x02), 1)
        modes = "imp acc imm zp zpx zpy izx izy rel abs abx aby ind"
        code = bytes.fromhex("ea0aa9a595b6a19190 8dbdb96c")
        self.assertEqual([known[op][1] for op in code], modes.split())
        self.assertEqual(known[0x24], ("bit", "zp"))
        self.assertEqual(known[0x00], ("brk", "imp"))

    def test_decodes_each_encoding(self) -> None:
        for swap in SWAPS:
            decode = opcodes.decoder(swap)
            for op, (name, mode) in opcodes.documented().items():
                with self.subTest(swap=swap, opcode=hex(op)):
                    data = bytes([opcodes.swap_opcode(op, swap), 0x34, 0x12])
                    insn = decode(data, 0)
                    self.assertEqual((insn.mnemonic, insn.mode), (name, mode))
                    self.assertEqual(insn.end, opcodes.length(op))

    def test_operand_and_register_effects(self) -> None:
        decode = opcodes.decoder()
        self.assertEqual(decode(b"\xad\x34\x12", 0).operand, 0x1234)
        self.assertEqual(decode(b"\x0a", 0).sets, "a")
        self.assertEqual(decode(b"\x06\x00", 0).sets, "")
        self.assertEqual(decode(b"\xc9\x00", 0).sets, "")
        self.assertEqual(decode(b"\xe8", 0).sets, "x")

    def test_refuses_unknown_and_truncated_code(self) -> None:
        decode = opcodes.decoder()
        self.assertIsNone(decode(b"\x02", 0))
        self.assertIsNone(decode(b"\xad\x34", 0))
        self.assertIsNone(decode(b"", 0))

    def test_spu_opcodes(self) -> None:
        decode = opcodes.decoder(spu=True)
        for op, (stand_in, macro) in opcodes.spu_opcodes().items():
            insn = decode(bytes([op, 1, 2]), 0)
            self.assertEqual(insn.mnemonic, macro)
            self.assertEqual(insn.end, opcodes.length(stand_in))
            self.assertNotIn(op, opcodes.documented())  # never hides a 6502 opcode
        self.assertEqual(decode(b"\x34", 0).sets, "x")
        self.assertEqual(decode(b"\xc2", 0).sets, "")
        with self.assertRaisesRegex(ValueError, "never opcode-swapped"):
            opcodes.decoder("d1_d4", spu=True)
