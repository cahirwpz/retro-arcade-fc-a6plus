#!/usr/bin/env python3
"""Build an MBR + FAT16 SD card image for the A6Plus hardware probe/dumper ROM.

Allocates contiguous /MASKROM.BIN, /FLASH.BIN, and /GAMES/DUMPER.NES files,
stamps verification sentinels matching src/roms/dumper/main.s, and patches the
allocated LBAs into the ROM copy's embedded A6PCFG01 block.
"""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

TOOLS_DIR = Path(__file__).resolve().parents[3] / "tools"
if str(TOOLS_DIR) not in sys.path:
    sys.path.insert(0, str(TOOLS_DIR))

import fat  # noqa: E402
import ines  # noqa: E402

MASK_SENTINEL = b"A6P_MASK_SLOT_00"
FLASH_SENTINEL = b"A6P_FLASH_SLOT00"
SLOT_CFG_MAGIC = b"A6PCFG01"
DEFAULT_CARD_MIB = 32
DEFAULT_MASK_BYTES = 4096
DEFAULT_FLASH_BYTES = 8 * 1024 * 1024
MAX_LOADER_ROM_BYTES = 1024 * 1024


def patch_slot_cfg(rom_data: bytearray, mask_lba: int, flash_lba: int) -> bool:
    """Patch mask/flash LBAs into an embedded A6PCFG01 block, if present."""
    cfg_pos = rom_data.find(SLOT_CFG_MAGIC)
    if cfg_pos == -1:
        return False
    if rom_data.find(SLOT_CFG_MAGIC, cfg_pos + 1) != -1:
        raise ValueError("multiple A6PCFG01 config markers found in ROM")
    if cfg_pos + 16 > len(rom_data):
        raise ValueError("truncated A6PCFG01 config block in ROM")
    struct.pack_into("<II", rom_data, cfg_pos + 8, mask_lba, flash_lba)
    return True


def make_sentinel_sector(magic: bytes, lba: int, size: int) -> bytes:
    """Build a 512-byte verification header sector for a pre-allocated dump slot."""
    if len(magic) != 16:
        raise ValueError("sentinel magic must be 16 bytes")
    sector = bytearray(fat.SECTOR)
    sector[0:16] = magic
    struct.pack_into("<II", sector, 16, lba, size)
    return bytes(sector)


def default_rom_name(rom_data: bytes | bytearray) -> str:
    """Derive a content-hashed 8.3 .NES name to bust the GAMETABL flash cache."""
    digest = hashlib.sha1(rom_data).hexdigest()[:4].upper()
    return f"DMP{digest}.NES"


def make_dumper_card(
    rom_path: Path,
    output: Path,
    *,
    size_mib: int = DEFAULT_CARD_MIB,
    mask_bytes: int = DEFAULT_MASK_BYTES,
    flash_bytes: int = DEFAULT_FLASH_BYTES,
    rom_name: str | None = None,
    force: bool = False,
) -> dict:
    """Create a fresh MBR+FAT16 card image with pre-allocated dump slots."""
    if size_mib <= 0:
        raise ValueError("--size-mib must be positive")
    if mask_bytes <= 0 or mask_bytes % fat.SECTOR != 0:
        raise ValueError("mask_bytes must be a positive multiple of 512")
    if flash_bytes <= 0 or flash_bytes % fat.SECTOR != 0:
        raise ValueError("flash_bytes must be a positive multiple of 512")
    with fat.open_regular(rom_path) as src:
        rom_size = fat.regular_size(src)
        rom_data = bytearray(fat.read_at(src, 0, rom_size))
    ines.parse(bytes(rom_data[: ines.HEADER_BYTES]), rom_size)
    if rom_size > MAX_LOADER_ROM_BYTES:
        raise ValueError("ROM exceeds the stock loader 1 MiB staging limit")

    chosen_name = (
        default_rom_name(rom_data) if rom_name is None else rom_name.strip().upper()
    )
    fat.encode_short_name(chosen_name)
    if not chosen_name.endswith(".NES"):
        raise ValueError("--rom-name must end with .NES")
    rom_fat_path = f"/GAMES/{chosen_name}"

    disk_sectors = (size_mib * 1024 * 1024) // fat.SECTOR
    layout = fat.plan_fat16(
        disk_sectors,
        [
            ("/MASKROM.BIN", mask_bytes),
            ("/FLASH.BIN", flash_bytes),
            (rom_fat_path, rom_size),
        ],
    )
    mask_alloc = layout.files["/MASKROM.BIN"]
    flash_alloc = layout.files["/FLASH.BIN"]
    patched_cfg = patch_slot_cfg(rom_data, mask_alloc.lba, flash_alloc.lba)

    payloads: dict[str, bytes | bytearray] = {
        "/MASKROM.BIN": make_sentinel_sector(
            MASK_SENTINEL, mask_alloc.lba, mask_alloc.size
        ),
        "/FLASH.BIN": make_sentinel_sector(
            FLASH_SENTINEL, flash_alloc.lba, flash_alloc.size
        ),
        rom_fat_path: rom_data,
    }
    with fat.atomic_output(output, force=force) as dst:
        files_meta = fat.write_fat16_image(dst, layout, payloads)

    return {
        "output": str(output),
        "image_bytes": disk_sectors * fat.SECTOR,
        "partition_lba": layout.geometry.start_lba,
        "sectors_per_cluster": layout.geometry.sectors_per_cluster,
        "rom_path": rom_fat_path,
        "patched_slot_cfg": patched_cfg,
        "files": files_meta,
    }


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rom", type=Path, required=True, help="dumper .nes ROM file")
    p.add_argument(
        "--output", type=Path, required=True, help="output FAT16 card image file"
    )
    p.add_argument(
        "--size-mib",
        type=int,
        default=DEFAULT_CARD_MIB,
        help="total card image size in MiB (default 32)",
    )
    p.add_argument(
        "--rom-name",
        help="8.3 .NES name inside /GAMES/ (default: content-hashed DMPxxxx.NES)",
    )
    p.add_argument(
        "--force", action="store_true", help="overwrite existing output image"
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        result = make_dumper_card(
            args.rom,
            args.output,
            size_mib=args.size_mib,
            rom_name=args.rom_name,
            force=args.force,
        )
        print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        print(f"mkcard: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
