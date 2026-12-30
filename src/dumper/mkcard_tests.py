"""Synthetic unit tests for the A6Plus dumper card image builder."""

import contextlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path

import mkcard
from ines_tests import HEADER, SIZE

SECTOR = 512


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = mkcard.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class DumperMkcardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.rom = self.root / "dumper.nes"
        self.rom.write_bytes(HEADER + bytes([0x5A]) * (SIZE - 16))

    def test_make_dumper_card_and_cfg_patch(self):
        rom_bytes = bytearray(HEADER + bytes(SIZE - 16))
        cfg_off = 0x200
        rom_bytes[cfg_off : cfg_off + 8] = mkcard.SLOT_CFG_MAGIC
        self.rom.write_bytes(rom_bytes)
        original_rom = self.rom.read_bytes()

        card_path = self.root / "dumper-card.img"
        meta = mkcard.make_dumper_card(
            self.rom, card_path, size_mib=3, mask_bytes=4096, flash_bytes=65536
        )
        self.assertEqual(self.rom.read_bytes(), original_rom)
        self.assertTrue(meta["patched_slot_cfg"])
        self.assertEqual(meta["partition_lba"], 63)

        mask_lba = meta["files"]["/MASKROM.BIN"]["lba"]
        flash_lba = meta["files"]["/FLASH.BIN"]["lba"]
        rom_fat_path = meta["rom_path"]
        self.assertTrue(rom_fat_path.startswith("/GAMES/DMP"))
        self.assertTrue(rom_fat_path.endswith(".NES"))
        rom_lba = meta["files"][rom_fat_path]["lba"]
        raw = card_path.read_bytes()

        m_sec = raw[mask_lba * SECTOR : (mask_lba + 1) * SECTOR]
        self.assertEqual(m_sec[:16], mkcard.MASK_SENTINEL)
        self.assertEqual(struct.unpack_from("<II", m_sec, 16), (mask_lba, 4096))

        f_sec = raw[flash_lba * SECTOR : (flash_lba + 1) * SECTOR]
        self.assertEqual(f_sec[:16], mkcard.FLASH_SENTINEL)
        self.assertEqual(struct.unpack_from("<II", f_sec, 16), (flash_lba, 65536))

        patched = raw[rom_lba * SECTOR + cfg_off : rom_lba * SECTOR + cfg_off + 16]
        self.assertEqual(patched[:8], mkcard.SLOT_CFG_MAGIC)
        self.assertEqual(struct.unpack_from("<II", patched, 8), (mask_lba, flash_lba))

        with self.assertRaisesRegex(FileExistsError, "--force"):
            mkcard.make_dumper_card(
                self.rom, card_path, size_mib=3, mask_bytes=4096, flash_bytes=65536
            )
        meta2 = mkcard.make_dumper_card(
            self.rom,
            card_path,
            size_mib=3,
            mask_bytes=4096,
            flash_bytes=65536,
            rom_name="dumper.nes",
            force=True,
        )
        self.assertEqual(meta2["rom_path"], "/GAMES/DUMPER.NES")
        self.assertEqual(meta2["files"]["/MASKROM.BIN"]["lba"], mask_lba)

        # Changing 1 byte in the ROM changes the auto-hashed filename.
        rom_bytes[-1] ^= 0xFF
        self.assertNotEqual(
            mkcard.default_rom_name(original_rom), mkcard.default_rom_name(rom_bytes)
        )

    def test_patch_slot_cfg_and_sentinels(self):
        buf = bytearray(b"\x00" * 32)
        self.assertFalse(mkcard.patch_slot_cfg(buf, 10, 20))
        buf[4:12] = mkcard.SLOT_CFG_MAGIC
        self.assertTrue(mkcard.patch_slot_cfg(buf, 10, 20))
        self.assertEqual(struct.unpack_from("<II", buf, 12), (10, 20))

        dup = bytearray(mkcard.SLOT_CFG_MAGIC + bytes(8) + mkcard.SLOT_CFG_MAGIC)
        with self.assertRaises(ValueError):
            mkcard.patch_slot_cfg(dup, 1, 2)
        with self.assertRaises(ValueError):
            mkcard.patch_slot_cfg(bytearray(mkcard.SLOT_CFG_MAGIC), 1, 2)

        sec = mkcard.make_sentinel_sector(mkcard.MASK_SENTINEL, 168, 4096)
        self.assertEqual(len(sec), SECTOR)
        self.assertEqual(sec[:16], mkcard.MASK_SENTINEL)
        self.assertEqual(struct.unpack_from("<II", sec, 16), (168, 4096))

    def test_refusals_and_cli(self):
        bad_rom = self.root / "bad.nes"
        bad_rom.write_bytes(b"not-ines")
        card = self.root / "card.img"

        with self.assertRaises(ValueError):
            mkcard.make_dumper_card(bad_rom, card, size_mib=3)
        with self.assertRaisesRegex(ValueError, r"\.NES"):
            mkcard.make_dumper_card(self.rom, card, size_mib=3, rom_name="BAD.BIN")

        code, out, err = run_cli(
            ["--rom", str(self.rom), "--output", str(card), "--size-mib", "1"]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("too small", err)

        code, out, err = run_cli(
            ["--rom", str(self.rom), "--output", str(card), "--size-mib", "20"]
        )
        self.assertEqual((code, err), (0, ""))
        meta = json.loads(out)
        self.assertEqual(meta["sectors_per_cluster"], 8)
        self.assertTrue(meta["files"]["/MASKROM.BIN"]["contiguous"])
        self.assertTrue(meta["files"]["/FLASH.BIN"]["contiguous"])
        self.assertTrue(meta["files"][meta["rom_path"]]["contiguous"])
