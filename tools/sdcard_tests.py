"""Synthetic FAT16/32 card images; no extracted game data."""

import struct
import tempfile
import unittest
from pathlib import Path

import sdcard
from ines_tests import HEADER, SIZE

SECTOR = 512
SLOT = "/BACK/TEST.NES"


def make_fixture(
    path,
    *,
    fat32=False,
    mbr=False,
    fragmented=False,
    corrupt=False,
    short_chain=False,
    cyclic=False,
):
    """Construct minimal valid FAT volumes with one synthetic iNES file."""
    total, reserved, fats, fat_sectors, root_entries = (
        (67000, 32, 1, 520, 0) if fat32 else (5000, 1, 2, 20, 16)
    )
    start = 1 if mbr else 0
    data_lba = start + reserved + fats * fat_sectors + (0 if fat32 else 1)
    data = bytearray((start + total) * SECTOR)
    b = start * SECTOR
    data[b : b + 3] = b"\xeb\x3c\x90"
    struct.pack_into("<HBHBH", data, b + 11, SECTOR, 1, reserved, fats, root_entries)
    data[b + 21] = 0xF8
    if fat32:
        struct.pack_into("<I", data, b + 32, total)
        struct.pack_into("<I", data, b + 36, fat_sectors)
        struct.pack_into("<I", data, b + 44, 2)
    else:
        struct.pack_into("<H", data, b + 19, total)
        struct.pack_into("<H", data, b + 22, fat_sectors)
    data[b + 510 : b + 512] = b"\x55\xaa"
    if mbr:
        data[446 + 4] = 0x0C if fat32 else 0x06
        struct.pack_into("<II", data, 446 + 8, start, total)
        data[510:512] = b"\x55\xaa"

    directory = 3 if fat32 else 2
    first = directory + 1
    count = (SIZE + SECTOR - 1) // SECTOR
    chain = list(range(first, first + count))
    if fragmented:
        chain[1], chain[2] = chain[2], chain[1]
    end = 0x0FFFFFFF if fat32 else 0xFFFF
    values = {0: end - 7, 1: end, directory: end}
    if fat32:
        values[2] = end
    values.update(zip(chain, [*chain[1:], end], strict=True))
    if short_chain:
        values[chain[-2]] = end
    if cyclic:
        values[chain[-1]] = chain[0]
    width = 4 if fat32 else 2
    for copy in range(fats):
        base = (start + reserved + copy * fat_sectors) * SECTOR
        for cluster, value in values.items():
            pos = base + cluster * width
            data[pos : pos + width] = value.to_bytes(width, "little")
        if corrupt and copy == 1:
            pos = base + first * width
            data[pos : pos + width] = end.to_bytes(width, "little")

    def cluster_pos(cluster):
        return (data_lba + cluster - 2) * SECTOR

    def entry(pos, name, attr, cluster, size):
        data[pos : pos + 11] = name
        data[pos + 11] = attr
        struct.pack_into("<H", data, pos + 26, cluster)
        struct.pack_into("<I", data, pos + 28, size)

    root = cluster_pos(2) if fat32 else (data_lba - 1) * SECTOR
    entry(root, b"BACK       ", 0x10, directory, 0)
    entry(cluster_pos(directory), b"TEST    NES", 0x20, first, SIZE)
    content = HEADER + bytes([0xA5]) * (SIZE - 16)
    for i, cluster in enumerate(chain):
        chunk = content[i * SECTOR : (i + 1) * SECTOR]
        pos = cluster_pos(cluster)
        data[pos : pos + len(chunk)] = chunk
    path.write_bytes(data)
    return cluster_pos(first)


class SDCardTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source = root / "card.img"
        self.new = root / "test.nes"
        self.output = root / "new.img"
        self.new.write_bytes(HEADER + bytes([0x5A]) * (SIZE - 16))

    def inject(self, **kwargs):
        return sdcard.inject(self.source, SLOT, self.new, self.output, **kwargs)

    def test_fat16_copy(self):
        offset = make_fixture(self.source)
        original = self.source.read_bytes()
        result = self.inject(expected_offset=offset)
        self.assertEqual(result["file_offset"], hex(offset))
        self.assertEqual(self.source.read_bytes(), original)
        expected = original[:offset] + self.new.read_bytes() + original[offset + SIZE :]
        self.assertEqual(self.output.read_bytes(), expected)

    def test_fat32_mbr(self):
        offset = make_fixture(self.source, fat32=True, mbr=True)
        with self.source.open("rb") as source:
            volume = sdcard.Volume(source)
            self.assertEqual(volume.g.bits, 32)
            self.assertEqual(volume.g.start_lba, 1)
            self.assertEqual(volume.extent(volume.lookup(SLOT.lower())), (offset, True))
        self.inject(expected_offset=offset)
        with self.output.open("rb") as output:
            self.assertEqual(
                sdcard.read_at(output, offset, SIZE), self.new.read_bytes()
            )

    def test_explicit_partition(self):
        make_fixture(self.source, mbr=True)
        with self.source.open("rb") as source:
            self.assertEqual(sdcard.Volume(source, 1).g.bits, 16)

    def test_invalid_allocation(self):
        for kwargs in (
            {"fragmented": True},
            {"corrupt": True},
            {"short_chain": True},
            {"cyclic": True},
        ):
            with self.subTest(kwargs=kwargs):
                make_fixture(self.source, **kwargs)
                with self.assertRaises(ValueError):
                    self.inject()
                self.assertFalse(self.output.exists())

    def test_wrong_offset(self):
        make_fixture(self.source)
        with self.assertRaisesRegex(ValueError, "offset"):
            self.inject(expected_offset=0)
        self.assertFalse(self.output.exists())

    def test_mismatch_header(self):
        make_fixture(self.source)
        payload = bytearray(self.new.read_bytes())
        payload[6] |= 1
        self.new.write_bytes(payload)
        with self.assertRaisesRegex(ValueError, "header"):
            self.inject()
        self.assertFalse(self.output.exists())

    def test_no_overwrite(self):
        make_fixture(self.source)
        self.output.write_bytes(b"untouched")
        with self.assertRaises(FileExistsError):
            self.inject()
        self.assertEqual(self.output.read_bytes(), b"untouched")
        with self.assertRaises(FileExistsError):
            sdcard.inject(self.source, SLOT, self.new, self.source)

    def test_truncated_card(self):
        make_fixture(self.source)
        with self.source.open("r+b") as stream:
            stream.truncate(SECTOR * 200)
        with self.assertRaises(ValueError):
            self.inject()

    def test_missing_path(self):
        make_fixture(self.source)
        with self.assertRaisesRegex(ValueError, "not found"):
            sdcard.inject(self.source, "/BACK/NONE.NES", self.new, self.output)
