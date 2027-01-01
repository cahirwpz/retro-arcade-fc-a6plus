"""Unit tests for opcode tables, decoding and bit swaps."""

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

import disasm
from vt369lib import opcodes

# How da65 writes the operand of each addressing mode, with N for a number
DA65_OPERANDS = {"imp": "", "acc": "a", "imm": "#N", "ind": "(N)"}
DA65_OPERANDS |= {"zp": "N", "zpx": "N,x", "zpy": "N,y", "izx": "(N,x)", "izy": "(N),y"}
DA65_OPERANDS |= {"rel": "N", "abs": "N", "abx": "N,x", "aby": "N,y"}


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


class DecoderTests(unittest.TestCase):
    def test_documented_set(self) -> None:
        self.assertEqual(len(opcodes.OPCODES), 151)
        self.assertEqual(opcodes.length(0x02), 1)

    def test_matches_da65(self) -> None:
        # $34 and $12 are undocumented, so leftover operand bytes stay .byte.
        code = b"".join(bytes([op, 0x34, 0x12]) for op in range(256))
        with tempfile.TemporaryDirectory() as td:
            image = Path(td) / "all.bin"
            image.write_bytes(code)
            args = ["--cpu", "6502", "--comments", "4", "--start-addr", "0x4000"]
            listing = subprocess.run(
                [disasm.find_da65(), *args, image],
                capture_output=True,
                check=True,
                encoding="ascii",
            ).stdout
        line = re.compile(
            r"(?:L\w+:)?\s+(\S+)\s*(.*?)\s*; (\w{4}) (\w\w)((?: \w\w)*)  "
        )
        found = {}
        for match in filter(None, map(line.match, listing.splitlines())):
            name, operand, addr, opcode, rest = match.groups()
            if (int(addr, 16) - 0x4000) % 3 == 0 and not name.startswith("."):
                shape = re.sub(r"(?:L|\$)\w+", "N", operand)
                found[int(opcode, 16)] = (name, shape, len(rest) // 3)
        want = {
            op: (name, DA65_OPERANDS[mode], opcodes.MODES[mode].operand_bytes)
            for op, (name, mode) in opcodes.OPCODES.items()
        }
        self.assertEqual(found, want)

    def test_decodes_each_encoding(self) -> None:
        for swap in opcodes.SWAPS:
            decode = opcodes.decoder(swap)
            for op, (name, mode) in opcodes.OPCODES.items():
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
            self.assertNotIn(op, opcodes.OPCODES)  # never hides a 6502 opcode
        self.assertEqual(decode(b"\x34", 0).sets, "x")
        self.assertEqual(decode(b"\xc2", 0).sets, "")
        with self.assertRaisesRegex(ValueError, "never opcode-swapped"):
            opcodes.decoder("d1_d4", spu=True)
