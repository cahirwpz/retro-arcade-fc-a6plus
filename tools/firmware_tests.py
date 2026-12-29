"""Synthetic fixtures for the LCD table grammar."""

import hashlib
import unittest

import firmware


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
