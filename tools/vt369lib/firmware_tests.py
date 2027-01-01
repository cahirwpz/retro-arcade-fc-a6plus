"""Synthetic fixtures for the LCD table grammar."""

import hashlib
import unittest

from vt369lib import firmware


def fixture():
    result = bytearray(b"padding")
    for i, (command, count, _) in enumerate(firmware.COMMANDS):
        if i >= 2:
            result.append(0xFE)
        result.append(command)
        result.extend(bytes(count))
    result.append(0xFF)
    return bytes(result)


class FirmwareTests(unittest.TestCase):
    def test_identity(self):
        data = b"synthetic test"
        result = firmware.identify(data)
        self.assertEqual(result["bytes"], len(data))
        self.assertEqual(result["sha1"], hashlib.sha1(data).hexdigest())
        self.assertFalse(result["matches_reference"])

    def test_decode(self):
        records = firmware.decode(fixture(), 7)
        self.assertEqual(len(records), 19)
        self.assertEqual(records[0]["command"], "11")
        self.assertEqual(records[-1]["command"], "2c")

    def test_reject(self):
        data = fixture()
        for bad, offset in [(data, -1), (data, len(data)), (data[:-1], 7), (data, 8)]:
            with self.subTest(offset=offset), self.assertRaises(ValueError):
                firmware.decode(bad, offset)

    def test_bad_marker(self):
        data = bytearray(fixture())
        data[10] = 0
        with self.assertRaises(ValueError):
            firmware.decode(data, 7)


def games_fixture(
    entries: list[tuple[bytes, bytes]] | None = None,
    *,
    table_offset: int = 0,
    total_size: int | None = None,
) -> bytes:
    """Build a synthetic 16 KiB menu bank with descriptor entries."""
    if entries is None:
        # cfg[1]=0xEF -> outer=(0xEF+0x11)&0xFF=0x00 -> prg_offset = bank0*8K
        entries = [
            (bytes([0x00, 0xEF, 0x02, 0x05, 0x00, 0x00]), b"Synth Alpha"),
            (bytes([0x01, 0xEF, 0x04, 0x04, 0x00, 0x00]), b"Synth Beta"),
        ]
    size = (
        total_size if total_size is not None else max(table_offset + 0x10000, 0x10000)
    )
    buf = bytearray(size)
    cursor = 0x0575  # CPU $8575 inside $8000-$BFFF
    for i, (cfg, title) in enumerate(entries):
        ptr_pos = table_offset + firmware.MENU_PTR_TABLE_OFFSET + i * 2
        buf[ptr_pos : ptr_pos + 2] = (0x8000 + cursor).to_bytes(2, "little")
        ent_pos = table_offset + cursor
        blob = cfg + firmware.MENU_TITLE_MARKER + title + b"\x00"
        buf[ent_pos : ent_pos + len(blob)] = blob
        cursor += len(blob)
    # Synthetic 6502 reset vectors for 16 KiB (0x4000) and 32 KiB (0x8000) slots
    if size >= 0x10000:
        buf[0x7FFC:0x7FFE] = (0xC123).to_bytes(2, "little")
        buf[0xFFFC:0xFFFE] = (0x8456).to_bytes(2, "little")
    return bytes(buf)


class BuiltinGamesTests(unittest.TestCase):
    def test_decode_games_and_tsv(self):
        data = games_fixture()
        games = firmware.decode_games(data, table_offset=0)
        self.assertEqual(len(games), 2)
        self.assertEqual(games[0]["title"], "Synth Alpha")
        self.assertEqual(games[0]["prg_offset"], "0x004000")
        self.assertEqual(games[0]["prg_bytes"], 16384)
        self.assertEqual(games[0]["reset_vector"], "$c123")
        self.assertEqual(games[1]["title"], "Synth Beta")
        self.assertEqual(games[1]["prg_offset"], "0x008000")
        self.assertEqual(games[1]["prg_bytes"], 32768)
        self.assertEqual(games[1]["reset_vector"], "$8456")

        tsv = firmware.format_games_tsv(games)
        lines = tsv.splitlines()
        self.assertEqual(len(lines), 3)
        self.assertIn("Synth Alpha\t0x004000\t0x007fff\t16\t$c123", lines[1])

    def test_decode_games_refusals(self):
        # Out-of-bounds table offset
        with self.assertRaises(ValueError):
            firmware.decode_games(bytes(0x100), table_offset=0)
        # Empty table (no pointers)
        with self.assertRaises(ValueError):
            firmware.decode_games(bytes(0x4000), table_offset=0)
        # Bad title marker
        bad_marker = bytearray(games_fixture())
        bad_marker[0x0575 + 6] = 0xFF
        with self.assertRaises(ValueError):
            firmware.decode_games(bytes(bad_marker), table_offset=0)
        # Unsupported PRG size code (6)
        bad_ps = games_fixture(
            [(bytes([0x00, 0xEF, 0x02, 0x06, 0x00, 0x00]), b"Bad PS")]
        )
        with self.assertRaises(ValueError):
            firmware.decode_games(bad_ps, table_offset=0)
        # Non-ASCII title
        bad_title = games_fixture(
            [(bytes([0x00, 0xEF, 0x02, 0x05, 0x00, 0x00]), b"\x80\x81")]
        )
        with self.assertRaises(ValueError):
            firmware.decode_games(bad_title, table_offset=0)
