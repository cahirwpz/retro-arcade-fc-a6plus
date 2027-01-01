#!/usr/bin/env python3
"""Build an SD card image with homebrew for the stock A6Plus loader, using mtools.

  mkcard.py build/dumper.nes build/tester.nes --output build/card.img

ROMs go to /GAMES under names with a hash, because the loader caches by name. A ROM
with an A6PCFG01 block, such as the dumper, gets the sectors of /MASKROM.BIN and
/FLASH.BIN in that block, so it can write its dumps there without knowing FAT.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

SECTOR = 512
IMAGE_BYTES = 32 << 20
MAX_ROM_BYTES = 1 << 20  # staging limit of the stock loader
# A layout that the stock loader is known to boot
START_LBA, CLUSTER_SECTORS, FAT16 = 63, 8, 0x06
CONFIG = b"A6PCFG01"  # followed by the two slot LBAs, in the order of SLOTS
SLOTS = {  # file: size and the sentinel that the dumper looks for before writing
    "MASKROM.BIN": (4096, b"A6P_MASK_SLOT_00"),
    "FLASH.BIN": (8 << 20, b"A6P_FLASH_SLOT00"),
}


def _mtool(image: Path, name: str, *args: str, data: bytes | None = None) -> str:
    """Run one mtools program on the partition."""
    partition = f"{image}@@{START_LBA * SECTOR}"
    cmd = [name, "-i", partition, *args]
    run = subprocess.run(cmd, input=data, capture_output=True)
    if run.returncode:
        raise ValueError(f"{name}: {run.stderr.decode().strip()}")
    return run.stdout.decode()


def _format(image: Path) -> None:
    sectors = IMAGE_BYTES // SECTOR - START_LBA
    entry = struct.pack(
        "<B3sB3sII", 0, b"\1\1\0", FAT16, b"\xfe\xff\xff", START_LBA, sectors
    )
    with image.open("wb") as file:
        file.write(bytes(446) + entry + bytes(48) + b"\x55\xaa")
        file.truncate(IMAGE_BYTES)
    geometry = ["-h", "255", "-s", "63", "-H", str(START_LBA)]
    _mtool(
        image,
        "mformat",
        "-T",
        str(sectors),
        *geometry,
        "-c",
        str(CLUSTER_SECTORS),
        "::",
    )


def _add_slot(image: Path, name: str) -> int:
    """Create a dump file with its sentinel, and return its first sector."""
    size, sentinel = SLOTS[name]
    mark = hashlib.sha256(name.encode()).digest() * (SECTOR // 32)
    _mtool(image, "mcopy", "-", f"::{name}", data=mark.ljust(size, b"\0"))
    if not re.search(r"<\d+(-\d+)?>\s*$", _mtool(image, "mshowfat", f"::{name}")):
        raise ValueError(f"{name} is not in one piece")
    offset = image.read_bytes().index(mark)
    header = sentinel + struct.pack("<II", offset // SECTOR, size)
    with image.open("r+b") as file:
        file.seek(offset)
        file.write(header.ljust(SECTOR, b"\0"))
    return offset // SECTOR


def make_card(roms: list[Path], image: Path) -> list[str]:
    """Write the image; return the names of the ROMs on it."""
    if not shutil.which("mformat"):
        raise ValueError("mtools not found; run 'sudo apt install mtools'")
    if image.exists() and not image.is_file():
        raise ValueError(f"{image} is not a regular file; never write to a card")
    _format(image)
    slots = struct.pack("<II", *(_add_slot(image, name) for name in SLOTS))
    _mtool(image, "mmd", "::GAMES")
    names = []
    for path in roms:
        rom = path.read_bytes()
        if rom[:4] != b"NES\x1a" or len(rom) > MAX_ROM_BYTES:
            raise ValueError(f"{path}: not an iNES file of at most 1 MiB")
        at = rom.find(CONFIG) + len(CONFIG)
        if at >= len(CONFIG):
            rom = rom[:at] + slots + rom[at + len(slots) :]
        digest = hashlib.sha1(rom).hexdigest()
        names.append(f"{path.stem[:3]}{digest[:4]}.NES".upper())
        _mtool(image, "mcopy", "-", f"::GAMES/{names[-1]}", data=rom)
    return names


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("roms", type=Path, nargs="+")
    parser.add_argument(
        "--output", type=Path, required=True, help="replaced if present"
    )
    args = parser.parse_args(argv)
    try:
        for name in make_card(args.roms, args.output):
            print(f"{args.output}: /GAMES/{name}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"mkcard: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
