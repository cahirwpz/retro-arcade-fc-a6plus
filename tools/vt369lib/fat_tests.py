"""Synthetic unit tests for generic FAT16/32 parsing, FAT16 building, and file I/O."""

import tempfile
import unittest
from pathlib import Path

from vt369lib import fat


class FatTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_short_name_encoding_and_paths(self):
        self.assertEqual(fat.encode_short_name("games"), b"GAMES      ")
        self.assertEqual(fat.encode_short_name("dumper.nes"), b"DUMPER  NES")
        self.assertEqual(
            fat.split_short_path("/games/dumper.nes"), ["GAMES", "DUMPER.NES"]
        )
        for bad in ("", ".", "..", "toolongname", "a.toolong", "a.b.c", "a.", "a b.c"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                fat.encode_short_name(bad)
        with self.assertRaises(ValueError):
            fat.encode_short_name("caf\u00e9.nes")

    def test_choose_fat16_geometry(self):
        geom = fat.choose_fat16_geometry(32 * 2048 - 63)
        self.assertEqual(geom.bits, 16)
        self.assertEqual(geom.sectors_per_cluster, 8)
        self.assertEqual(geom.start_lba, fat.DEFAULT_START_LBA)
        self.assertGreater(geom.clusters, fat.FAT12_MAX_CLUSTERS)
        self.assertLessEqual(geom.clusters, fat.FAT16_MAX_CLUSTERS)
        with self.assertRaises(ValueError):
            fat.choose_fat16_geometry(2000)

    def test_plan_and_write_fat16_roundtrip(self):
        disk_sectors = 3 * 2048
        layout = fat.plan_fat16(
            disk_sectors,
            [
                ("/alpha.bin", 2048),
                ("/sub/beta.dat", 1024),
            ],
        )
        self.assertIn("SUB", layout.directories)
        alpha = layout.files["/ALPHA.BIN"]
        beta = layout.files["/SUB/BETA.DAT"]
        payloads = {
            "/ALPHA.BIN": b"\x11" * 512,
            "/SUB/BETA.DAT": b"\x22" * 1024,
        }
        img = self.root / "disk.img"
        with fat.atomic_output(img, force=False) as dst:
            meta = fat.write_fat16_image(dst, layout, payloads)
        self.assertEqual(meta["/ALPHA.BIN"]["lba"], alpha.lba)
        self.assertEqual(meta["/SUB/BETA.DAT"]["lba"], beta.lba)

        with fat.open_regular(img) as stream:
            vol = fat.Volume(stream)
            self.assertEqual(vol.g.bits, 16)
            a_ent = vol.lookup("/alpha.bin")
            a_off, a_contig = vol.extent(a_ent)
            self.assertTrue(a_contig)
            self.assertEqual(a_off, alpha.lba * fat.SECTOR)
            self.assertEqual(fat.read_at(stream, a_off, 512), b"\x11" * 512)
            self.assertEqual(fat.read_at(stream, a_off + 512, 512), bytes(512))

            b_ent = vol.lookup("/SUB/BETA.DAT")
            b_off, b_contig = vol.extent(b_ent)
            self.assertTrue(b_contig)
            self.assertEqual(fat.read_at(stream, b_off, 1024), b"\x22" * 1024)

    def test_plan_fat16_refusals(self):
        with self.assertRaises(ValueError):
            fat.plan_fat16(1000, [("/A.BIN", 512)])
        with self.assertRaises(ValueError):
            fat.plan_fat16(3 * 2048, [("/A/B/C.BIN", 512)])
        with self.assertRaises(ValueError):
            fat.plan_fat16(3 * 2048, [("/A.BIN", 512), ("/a.bin", 512)])
        with self.assertRaises(ValueError):
            fat.plan_fat16(3 * 2048, [("/BIG.BIN", 4 * 1024 * 1024)])

    def test_atomic_output_rollback_and_force(self):
        target = self.root / "out.img"
        # Failure during exclusive write leaves no partial file behind.
        with (
            self.assertRaises(RuntimeError),
            fat.atomic_output(target, force=False) as dst,
        ):
            dst.write(b"partial")
            raise RuntimeError("boom")
        self.assertFalse(target.exists())

        with fat.atomic_output(target, force=False) as dst:
            dst.write(b"original")
        self.assertEqual(target.read_bytes(), b"original")

        # Existing file refused without force.
        with self.assertRaises(FileExistsError), fat.atomic_output(target, force=False):
            pass
        self.assertEqual(target.read_bytes(), b"original")

        # Failure during force write preserves the previous file untouched.
        with (
            self.assertRaises(RuntimeError),
            fat.atomic_output(target, force=True) as dst,
        ):
            dst.write(b"corrupt")
            raise RuntimeError("abort")
        self.assertEqual(target.read_bytes(), b"original")

        # Successful force write replaces atomically.
        with fat.atomic_output(target, force=True) as dst:
            dst.write(b"updated")
        self.assertEqual(target.read_bytes(), b"updated")

        # Refuses overwriting a directory even with force=True.
        subdir = self.root / "adir"
        subdir.mkdir()
        with (
            self.assertRaisesRegex(ValueError, "non-regular"),
            fat.atomic_output(subdir, force=True),
        ):
            pass

    def test_forced_output_keeps_the_umask_mode(self):
        modes = []
        for name, force in (("plain.img", False), ("forced.img", True)):
            path = self.root / name
            with fat.atomic_output(path, force=force) as dst:
                dst.write(b"data")
            modes.append(path.stat().st_mode)
        self.assertEqual(modes[0], modes[1])
        self.assertEqual(
            sorted(p.name for p in self.root.iterdir()), ["forced.img", "plain.img"]
        )
