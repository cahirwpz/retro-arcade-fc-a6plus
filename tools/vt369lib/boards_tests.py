"""Synthetic unit tests for tools/vt369lib/boards.py."""

from __future__ import annotations

import hashlib
import unittest
from unittest import mock

from vt369lib import boards


class BoardProfileTests(unittest.TestCase):
    def test_get_board_and_unknown_refusal(self) -> None:
        a6 = boards.get_board("a6plus")
        self.assertEqual(a6.id, "a6plus")
        self.assertEqual(a6.flash_bytes, 8 * 1024 * 1024)
        self.assertTrue(a6.lcd_offsets)
        self.assertIsNotNone(a6.menu_bank_offset)

        gb50 = boards.get_board("gb50_150")
        self.assertEqual(gb50.id, "gb50_150")
        self.assertEqual(gb50.flash_bytes, 16 * 1024 * 1024)
        self.assertEqual(gb50.lcd_offsets, ())
        self.assertIsNone(gb50.menu_bank_offset)

        with self.assertRaises(ValueError):
            boards.get_board("nonexistent_board")

    def test_detect_board_by_sha1(self) -> None:
        for profile in boards.BOARDS.values():
            self.assertEqual(boards.detect_board(profile.flash_sha1), profile)
        self.assertIsNone(boards.detect_board("0" * 40))

    def test_on_die_rom_detection_and_refusals(self) -> None:
        self.assertFalse(boards.has_vt369_spu_rom(b"\x00" * 2048))
        self.assertIsNone(boards.identify_on_die_rom(b"\x00" * 2048))

        synth = bytes(range(256)) * 16
        self.assertFalse(boards.has_vt369_spu_rom(synth))
        self.assertIsNone(boards.identify_on_die_rom(synth))

        spu_sha256 = hashlib.sha256(synth[:2048]).hexdigest()
        full_sha1 = hashlib.sha1(synth).hexdigest()
        with mock.patch.object(boards, "VT369_SPU_HALF_SHA256", spu_sha256):
            self.assertTrue(boards.has_vt369_spu_rom(synth))
            self.assertEqual(boards.identify_on_die_rom(synth), "vt369_spu_other")
        with mock.patch.dict(boards.ON_DIE_ROMS, {full_sha1: "vt369_std"}):
            self.assertEqual(boards.identify_on_die_rom(synth), "vt369_std")
        dump = {"part": "on_die_rom", "sha1": full_sha1}
        dump["console"] = {"internal_rom": "vt369_otp"}
        with mock.patch.object(
            boards.sources, "reference_dumps", return_value={"R9": dump}
        ):
            self.assertEqual(boards.identify_on_die_rom(synth), "vt369_otp")


if __name__ == "__main__":
    unittest.main()
