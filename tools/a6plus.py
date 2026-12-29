#!/usr/bin/env python3
"""Read-only A6Plus analysis and safe copy-based ROM injection."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

import firmware
import ines
import sdcard


def number(text: str) -> int:
    return int(text, 0)


def rom_info(header: bytes, size: int) -> dict:
    rom = ines.parse(header, size)
    return {
        "header": rom.header.hex(),
        "mapper": rom.mapper,
        "prg_bytes": rom.prg_bytes,
        "chr_bytes": rom.chr_bytes,
        "bytes": rom.size,
    }


def read_regular(path: Path) -> bytes:
    with sdcard.open_regular(path) as stream:
        return sdcard.read_at(stream, 0, sdcard.regular_size(stream))


def inspect_card(path: Path, start_lba: int | None, short_path: str | None) -> dict:
    with sdcard.open_regular(path) as stream:
        volume = sdcard.Volume(stream, start_lba)
        result = asdict(volume.g)
        if short_path:
            entry = volume.lookup(short_path)
            offset, contiguous = volume.extent(entry)
            result["file"] = {
                "path": short_path,
                "offset": f"{offset:#x}",
                "bytes": entry.size,
                "contiguous": contiguous,
            }
            if contiguous and entry.size >= ines.HEADER_BYTES:
                header = sdcard.read_at(stream, offset, ines.HEADER_BYTES)
                try:
                    result["file"]["ines"] = rom_info(header, entry.size)
                except ValueError as exc:
                    result["file"]["ines_error"] = str(exc)
        return result


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("flash", "lcd", "rom"):
        cmd = sub.add_parser(name)
        cmd.add_argument("image", type=Path)
        if name == "lcd":
            cmd.add_argument(
                "--offset",
                type=number,
                action="append",
                help="file offset, repeatable; defaults to known reference tables",
            )
    card = sub.add_parser("card")
    card.add_argument("image", type=Path)
    card.add_argument("--start-lba", type=number)
    card.add_argument("--path", help="optional FAT 8.3 file path")
    inj = sub.add_parser("inject")
    inj.add_argument("image", type=Path)
    inj.add_argument("--path", required=True, help="FAT 8.3 target path")
    inj.add_argument("--rom", type=Path, required=True)
    inj.add_argument(
        "--output", type=Path, required=True, help="new regular image, must not exist"
    )
    inj.add_argument("--start-lba", type=number)
    inj.add_argument(
        "--expect-offset", type=number, help="optional byte offset cross-check"
    )
    return p


def run(args: argparse.Namespace) -> dict:
    if args.command == "flash":
        return firmware.identify(read_regular(args.image))
    if args.command == "lcd":
        data = read_regular(args.image)
        if args.offset is None and not firmware.identify(data)["matches_reference"]:
            raise ValueError(
                "unknown flash fingerprint; specify validated --offset values"
            )
        offsets = args.offset if args.offset is not None else firmware.LCD_OFFSETS
        return {
            "tables": [
                {"offset": f"{o:#x}", "commands": firmware.decode(data, o)}
                for o in offsets
            ]
        }
    if args.command == "rom":
        with sdcard.open_regular(args.image) as stream:
            size = sdcard.regular_size(stream)
            return rom_info(sdcard.read_at(stream, 0, ines.HEADER_BYTES), size)
    if args.command == "card":
        return inspect_card(args.image, args.start_lba, args.path)
    return sdcard.inject(
        args.image, args.path, args.rom, args.output, args.start_lba, args.expect_offset
    )


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        print(json.dumps(run(args), indent=2))
    except (OSError, ValueError) as exc:
        print(f"a6plus: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
