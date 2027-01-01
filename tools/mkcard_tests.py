"""Test of the card builder: reads an image back with mtools."""

import shutil
import struct
import subprocess
import tempfile
import unittest
from pathlib import Path

import mkcard


@unittest.skipUnless(shutil.which("mformat"), "needs mtools")
class CardTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.image = self.root / "card.img"

    def rom(self, name: str, body: bytes) -> Path:
        path = self.root / name
        path.write_bytes(b"NES\x1a" + bytes(12) + body.ljust(0x4000, b"\xea"))
        return path

    def test_image(self) -> None:
        roms = [
            self.rom("dumper.nes", b"code" + mkcard.CONFIG + bytes(8)),
            self.rom("tester.nes", b"tests"),
        ]
        names = mkcard.make_card(roms, self.image)
        self.assertRegex(" ".join(names), r"^DUM\w{4}\.NES TES\w{4}\.NES$")
        image = self.image.read_bytes()
        self.assertEqual(len(image), mkcard.IMAGE_BYTES)
        self.assertEqual(image[510:512], b"\x55\xaa")

        partition = f"{self.image}@@{mkcard.START_LBA * mkcard.SECTOR}"
        dumper, tester = (
            subprocess.check_output(["mtype", "-i", partition, f"::GAMES/{name}"])
            for name in names
        )
        self.assertEqual(tester, roms[1].read_bytes())
        at = dumper.index(mkcard.CONFIG) + 8
        slots = struct.unpack_from("<II", dumper, at)
        self.assertEqual(
            dumper[:at] + bytes(8) + dumper[at + 8 :], roms[0].read_bytes()
        )
        for lba, (size, sentinel) in zip(slots, mkcard.SLOTS.values(), strict=True):
            sector = image[lba * 512 : (lba + 1) * 512]
            want = sentinel + struct.pack("<II", lba, size)
            self.assertEqual(sector, want.ljust(512, b"\0"))

        # A changed ROM needs a new name to get past the cache of the loader.
        roms[1] = self.rom("tester.nes", b"more tests")
        self.assertNotEqual(mkcard.make_card(roms, self.image)[1], names[1])

    def test_refuses_devices_and_other_files(self) -> None:
        rom = self.rom("a.nes", b"")
        with self.assertRaisesRegex(ValueError, "not a regular file"):
            mkcard.make_card([rom], Path("/dev/null"))
        rom.write_bytes(b"text")
        with self.assertRaisesRegex(ValueError, "not an iNES file"):
            mkcard.make_card([rom], self.image)


if __name__ == "__main__":
    unittest.main()
