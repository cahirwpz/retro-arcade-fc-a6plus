"""Synthetic unit tests for the A6Plus multi-ROM FAT16 card image builder."""

import contextlib
import io
import json
import struct
import tempfile
import unittest
from pathlib import Path

import mkcard
from vt369lib.ines_tests import HEADER, SIZE, VT369_HEADER

SECTOR = 512


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = mkcard.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class MkcardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.dumper = self.root / "dumper.nes"
        self.tester = self.root / "tester.nes"
        self.dumper.write_bytes(HEADER + bytes([0x5A]) * (SIZE - 16))
        self.tester.write_bytes(VT369_HEADER + bytes([0xA5]) * (SIZE - 16))

    def test_multi_rom_card_with_dumper_slots(self):
        dmp_bytes = bytearray(HEADER + bytes(SIZE - 16))
        cfg_off = 0x200
        dmp_bytes[cfg_off : cfg_off + 8] = mkcard.SLOT_CFG_MAGIC
        self.dumper.write_bytes(dmp_bytes)
        original_dumper = self.dumper.read_bytes()
        original_tester = self.tester.read_bytes()

        card_path = self.root / "card.img"
        meta = mkcard.make_card(
            [("DMP", self.dumper), ("TST", self.tester)],
            card_path,
            size_mib=3,
            dumper_slots=True,
            mask_bytes=4096,
            flash_bytes=65536,
        )
        self.assertEqual(self.dumper.read_bytes(), original_dumper)
        self.assertEqual(self.tester.read_bytes(), original_tester)
        self.assertEqual(meta["partition_lba"], 63)
        self.assertEqual(len(meta["roms"]), 2)

        dmp_path, tst_path = meta["roms"]
        self.assertTrue(dmp_path.startswith("/GAMES/DMP"))
        self.assertTrue(tst_path.startswith("/GAMES/TST"))
        self.assertEqual(meta["patched_slot_cfg"], [dmp_path])

        mask_lba = meta["files"]["/MASKROM.BIN"]["lba"]
        flash_lba = meta["files"]["/FLASH.BIN"]["lba"]
        dmp_lba = meta["files"][dmp_path]["lba"]
        tst_lba = meta["files"][tst_path]["lba"]
        raw = card_path.read_bytes()

        m_sec = raw[mask_lba * SECTOR : (mask_lba + 1) * SECTOR]
        self.assertEqual(m_sec[:16], mkcard.MASK_SENTINEL)
        self.assertEqual(struct.unpack_from("<II", m_sec, 16), (mask_lba, 4096))

        f_sec = raw[flash_lba * SECTOR : (flash_lba + 1) * SECTOR]
        self.assertEqual(f_sec[:16], mkcard.FLASH_SENTINEL)
        self.assertEqual(struct.unpack_from("<II", f_sec, 16), (flash_lba, 65536))

        patched = raw[dmp_lba * SECTOR + cfg_off : dmp_lba * SECTOR + cfg_off + 16]
        self.assertEqual(patched[:8], mkcard.SLOT_CFG_MAGIC)
        self.assertEqual(struct.unpack_from("<II", patched, 8), (mask_lba, flash_lba))

        tst_slice = raw[tst_lba * SECTOR : tst_lba * SECTOR + SIZE]
        self.assertEqual(tst_slice, original_tester)

        with self.assertRaisesRegex(FileExistsError, "--force"):
            mkcard.make_card([("TST", self.tester)], card_path, size_mib=3)

        # Changing 1 byte in the ROM changes the auto-hashed filename.
        dmp_bytes[-1] ^= 0xFF
        self.assertNotEqual(
            mkcard.default_rom_name(original_dumper, "DMP"),
            mkcard.default_rom_name(dmp_bytes, "DMP"),
        )

    def test_simple_single_rom_card(self):
        card_path = self.root / "simple.img"
        meta = mkcard.make_card(
            [(None, self.tester)], card_path, size_mib=3, rom_name="tester.nes"
        )
        self.assertEqual(meta["roms"], ["/GAMES/TESTER.NES"])
        self.assertEqual(meta["patched_slot_cfg"], [])
        self.assertNotIn("/MASKROM.BIN", meta["files"])
        self.assertNotIn("/FLASH.BIN", meta["files"])
        self.assertTrue(meta["files"]["/GAMES/TESTER.NES"]["contiguous"])

    def test_slot_layout_changes_rom_name(self):
        def names(size_mib: int, dumper_slots: bool) -> list[str]:
            card = self.root / "layout.img"
            meta = mkcard.make_card(
                [("DMP", self.dumper)],
                card,
                size_mib=size_mib,
                dumper_slots=dumper_slots,
                flash_bytes=65536,
                force=True,
            )
            return meta["roms"]

        # Slot LBAs move with the card size, so the cached name must change too.
        self.assertNotEqual(names(20, True), names(40, True))
        self.assertEqual(names(20, True), names(20, True))
        # Without slots the ROM copy is unpatched and its name stays stable.
        self.assertEqual(names(20, False), names(40, False))

    def test_rom_spec_and_derived_prefix(self):
        self.assertEqual(mkcard.parse_rom_spec("a/b.nes"), (None, Path("a/b.nes")))
        self.assertEqual(mkcard.parse_rom_spec("dmp:b.nes"), ("DMP", Path("b.nes")))
        self.assertEqual(
            mkcard.parse_rom_spec("./x:y/b.nes"), (None, Path("./x:y/b.nes"))
        )
        meta = mkcard.make_card([(None, self.tester)], self.root / "p.img", size_mib=3)
        self.assertRegex(meta["roms"][0], r"^/GAMES/TES[0-9A-F]{4}\.NES$")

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
        with self.assertRaisesRegex(ValueError, "16 bytes"):
            mkcard.make_sentinel_sector(b"short", 168, 4096)

    def test_refusals_and_cli(self):
        bad_rom = self.root / "bad.nes"
        bad_rom.write_bytes(b"not-ines")
        card = self.root / "card.img"

        with self.assertRaises(ValueError):
            mkcard.make_card([(None, bad_rom)], card, size_mib=3)
        with self.assertRaisesRegex(ValueError, r"\.NES"):
            mkcard.make_card([(None, self.tester)], card, size_mib=3, rom_name="X.BIN")
        with self.assertRaisesRegex(ValueError, "single --rom"):
            mkcard.make_card(
                [("DMP", self.dumper), ("TST", self.tester)],
                card,
                size_mib=3,
                rom_name="ONE.NES",
            )
        with self.assertRaisesRegex(ValueError, "duplicate"):
            mkcard.make_card(
                [("TST", self.tester), ("TST", self.tester)], card, size_mib=3
            )

        with self.assertRaisesRegex(ValueError, "at least one"):
            mkcard.make_card([], card, size_mib=3)
        with self.assertRaisesRegex(ValueError, "must be positive"):
            mkcard.make_card([("TST", self.tester)], card, size_mib=0)
        for slot in ("mask_bytes", "flash_bytes"):
            for size in (0, 513):
                with self.assertRaisesRegex(ValueError, f"{slot} must be"):
                    mkcard.make_card(
                        [("DMP", self.dumper)],
                        card,
                        size_mib=3,
                        dumper_slots=True,
                        **{slot: size},
                    )
        big_rom = self.root / "big.nes"
        big_header = bytearray(HEADER)
        big_header[4], big_header[5] = 64, 1  # 1 MiB PRG + 8 KiB CHR
        big_rom.write_bytes(bytes(big_header) + bytes(64 * 16384 + 8192))
        with self.assertRaisesRegex(ValueError, "1 MiB"):
            mkcard.make_card([("BIG", big_rom)], card, size_mib=8)
        self.assertFalse(card.exists())

        code, out, err = run_cli(
            [
                "--rom",
                f"DMP:{self.dumper}",
                "--dumper-slots",
                "--output",
                str(card),
                "--size-mib",
                "1",
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("too small", err)

        code, out, err = run_cli(
            [
                "--rom",
                f"DMP:{self.dumper}",
                "--rom",
                f"TST:{self.tester}",
                "--dumper-slots",
                "--output",
                str(card),
                "--size-mib",
                "20",
            ]
        )
        self.assertEqual((code, err), (0, ""))
        meta = json.loads(out)
        self.assertEqual(meta["sectors_per_cluster"], 8)
        self.assertTrue(meta["files"]["/MASKROM.BIN"]["contiguous"])
        self.assertTrue(meta["files"]["/FLASH.BIN"]["contiguous"])
        for path in meta["roms"]:
            self.assertTrue(meta["files"][path]["contiguous"])
