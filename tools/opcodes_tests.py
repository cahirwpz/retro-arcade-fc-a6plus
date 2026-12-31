"""Unit tests for opcode bit swaps."""

import unittest

import opcodes


class SwapOpcodeTests(unittest.TestCase):
    def test_swaps_are_involutions(self) -> None:
        for swap in opcodes.SWAPS:
            for op in range(256):
                swapped = opcodes.swap_opcode(op, swap)
                self.assertEqual(opcodes.swap_opcode(swapped, swap), op)

    def test_known_bit_swaps(self) -> None:
        self.assertEqual(opcodes.swap_opcode(0xA9, "d5_d6"), 0xC9)
        self.assertEqual(opcodes.swap_opcode(0x8D, "d6_d7_d1_d2"), 0x4B)
        self.assertEqual(opcodes.swap_opcode(0xA9, "d6_d7_d1_d2"), 0x69)

    def test_rejects_unknown_swap(self) -> None:
        with self.assertRaises(ValueError):
            opcodes.swap_opcode(0x8D, "bogus_swap")
