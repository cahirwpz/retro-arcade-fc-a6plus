"""Tests for the strict iNES parser."""

import unittest

from vt369lib import ines

HEADER = bytes.fromhex("4e45531a020440000000000000000000")
SIZE = 65552
VT369_HEADER = bytes.fromhex("4e45531a0400000b01000700000a0000")


class InesTests(unittest.TestCase):
    def test_mapper4(self):
        rom = ines.parse(HEADER, SIZE)
        self.assertEqual((rom.mapper, rom.prg_bytes, rom.chr_bytes), (4, 32768, 32768))
        self.assertEqual(rom.size, SIZE)

    def test_mapper0(self):
        header = bytearray(HEADER)
        header[6] = 0
        self.assertEqual(ines.parse(bytes(header), SIZE).mapper, 0)

    def test_reject_unsupported_headers(self):
        for index, value in [(0, 0), (4, 0), (6, 0x44), (6, 0x20), (7, 8), (7, 1)]:
            with self.subTest(index=index, value=value):
                header = bytearray(HEADER)
                header[index] = value
                with self.assertRaises(ValueError):
                    ines.parse(bytes(header), SIZE)

    def test_vt369(self):
        rom = ines.parse(VT369_HEADER, SIZE)
        self.assertEqual((rom.mapper, rom.prg_bytes, rom.chr_bytes), (256, 65536, 0))

    def test_reject_other_nes2_headers(self):
        # PRG 0, separate CHR, loader-refused mapper nibble, submapper, console type.
        for index, value in [(4, 0), (5, 1), (6, 0x40), (8, 0x11), (13, 0x09)]:
            with self.subTest(index=index, value=value):
                header = bytearray(VT369_HEADER)
                header[index] = value
                with self.assertRaises(ValueError):
                    ines.parse(bytes(header), SIZE)

    def test_size(self):
        for size in (SIZE - 1, SIZE + 512):
            with self.assertRaises(ValueError):
                ines.parse(HEADER, size)
        with self.assertRaises(ValueError):
            ines.parse(HEADER[:15], SIZE)
