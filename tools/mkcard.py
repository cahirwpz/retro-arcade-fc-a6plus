#!/usr/bin/env python3
"""Build an MBR + FAT16 SD card image holding one or more A6Plus .NES ROMs.

Writes content-hashed /GAMES/<PFX>xxxx.NES entries to bust the stock loader's
GAMETABL flash cache. With --dumper-slots, also allocates contiguous
/MASKROM.BIN and /FLASH.BIN verification slots and patches their LBAs into any
ROM containing the embedded A6PCFG01 marker.
"""

import argparse
import hashlib
import json
import struct
import sys
from pathlib import Path

from vt369lib import fat, ines

MASK_SENTINEL = b"A6P_MASK_SLOT_00"
FLASH_SENTINEL = b"A6P_FLASH_SLOT00"
SLOT_CFG_MAGIC = b"A6PCFG01"
DEFAULT_SIMPLE_MIB = 8
DEFAULT_DUMPER_MIB = 32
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


def default_rom_name(
    rom_data: bytes | bytearray, prefix: str = "ROM", salt: bytes = b""
) -> str:
    """Derive a content-hashed 8.3 .NES name to bust the GAMETABL flash cache.

    salt covers later changes to the ROM copy, such as patched slot LBAs.
    """
    clean = "".join(ch for ch in prefix.upper() if ch.isalnum())[:4] or "ROM"
    hash_len = min(4, 8 - len(clean))
    digest = hashlib.sha1(rom_data + salt).hexdigest()[:hash_len].upper()
    return f"{clean}{digest}.NES"


def parse_rom_spec(spec: str) -> tuple[str | None, Path]:
    """Parse an optional PREFIX:PATH ROM specification."""
    if ":" in spec:
        prefix, raw_path = spec.split(":", 1)
        if prefix and "/" not in prefix and "\\" not in prefix:
            return prefix.strip().upper(), Path(raw_path)
    return None, Path(spec)


def _derive_prefix(rom_path: Path, explicit: str | None) -> str:
    if explicit is not None:
        return explicit
    stem = "".join(ch for ch in rom_path.stem.upper() if ch.isalnum())
    return stem[:3] or "ROM"


def make_card(
    rom_specs: list[tuple[str | None, Path]],
    output: Path,
    *,
    size_mib: int | None = None,
    dumper_slots: bool = False,
    mask_bytes: int = DEFAULT_MASK_BYTES,
    flash_bytes: int = DEFAULT_FLASH_BYTES,
    rom_name: str | None = None,
    force: bool = False,
) -> dict:
    """Create a fresh MBR+FAT16 card image with one or more /GAMES/*.NES ROMs."""
    if not rom_specs:
        raise ValueError("at least one --rom is required")
    if rom_name is not None and len(rom_specs) != 1:
        raise ValueError("--rom-name can only be used with a single --rom")

    chosen_mib = (
        size_mib
        if size_mib is not None
        else (DEFAULT_DUMPER_MIB if dumper_slots else DEFAULT_SIMPLE_MIB)
    )
    if chosen_mib <= 0:
        raise ValueError("--size-mib must be positive")
    if dumper_slots:
        if mask_bytes <= 0 or mask_bytes % fat.SECTOR != 0:
            raise ValueError("mask_bytes must be a positive multiple of 512")
        if flash_bytes <= 0 or flash_bytes % fat.SECTOR != 0:
            raise ValueError("flash_bytes must be a positive multiple of 512")

    disk_sectors = (chosen_mib * 1024 * 1024) // fat.SECTOR
    planned_files: list[tuple[str, int]] = []
    salt = b""
    if dumper_slots:
        # Slot LBAs are patched into the ROM after naming and depend on these.
        salt = struct.pack("<III", disk_sectors, mask_bytes, flash_bytes)
        planned_files.append(("/MASKROM.BIN", mask_bytes))
        planned_files.append(("/FLASH.BIN", flash_bytes))

    loaded_roms: list[tuple[str, bytearray]] = []
    seen_paths: set[str] = set()
    for prefix, rom_path in rom_specs:
        with fat.open_regular(rom_path) as src:
            rom_size = fat.regular_size(src)
            rom_data = bytearray(fat.read_at(src, 0, rom_size))
        ines.parse(bytes(rom_data[: ines.HEADER_BYTES]), rom_size)
        if rom_size > MAX_LOADER_ROM_BYTES:
            raise ValueError(
                f"{rom_path}: ROM exceeds the stock loader 1 MiB staging limit"
            )
        chosen_name = (
            default_rom_name(rom_data, _derive_prefix(rom_path, prefix), salt)
            if rom_name is None
            else rom_name.strip().upper()
        )
        fat.encode_short_name(chosen_name)
        if not chosen_name.endswith(".NES"):
            raise ValueError("--rom-name must end with .NES")
        rom_fat_path = f"/GAMES/{chosen_name}"
        if rom_fat_path in seen_paths:
            raise ValueError(f"duplicate /GAMES target path: {rom_fat_path}")
        seen_paths.add(rom_fat_path)
        planned_files.append((rom_fat_path, rom_size))
        loaded_roms.append((rom_fat_path, rom_data))

    layout = fat.plan_fat16(disk_sectors, planned_files)

    payloads: dict[str, bytes | bytearray] = {}
    patched_roms: list[str] = []
    if dumper_slots:
        mask_alloc = layout.files["/MASKROM.BIN"]
        flash_alloc = layout.files["/FLASH.BIN"]
        payloads["/MASKROM.BIN"] = make_sentinel_sector(
            MASK_SENTINEL, mask_alloc.lba, mask_alloc.size
        )
        payloads["/FLASH.BIN"] = make_sentinel_sector(
            FLASH_SENTINEL, flash_alloc.lba, flash_alloc.size
        )
        for rom_fat_path, rom_data in loaded_roms:
            if patch_slot_cfg(rom_data, mask_alloc.lba, flash_alloc.lba):
                patched_roms.append(rom_fat_path)

    for rom_fat_path, rom_data in loaded_roms:
        payloads[rom_fat_path] = rom_data

    with fat.atomic_output(output, force=force) as dst:
        files_meta = fat.write_fat16_image(dst, layout, payloads)

    return {
        "output": str(output),
        "image_bytes": disk_sectors * fat.SECTOR,
        "partition_lba": layout.geometry.start_lba,
        "sectors_per_cluster": layout.geometry.sectors_per_cluster,
        "roms": [path for path, _ in loaded_roms],
        "patched_slot_cfg": patched_roms,
        "files": files_meta,
    }


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "--rom",
        action="append",
        required=True,
        help="ROM to include as PATH or PREFIX:PATH (repeatable)",
    )
    p.add_argument(
        "--output", type=Path, required=True, help="output FAT16 card image file"
    )
    p.add_argument(
        "--size-mib",
        type=int,
        help="total card image size in MiB (default 32 with --dumper-slots, else 8)",
    )
    p.add_argument(
        "--dumper-slots",
        action="store_true",
        help="allocate /MASKROM.BIN and /FLASH.BIN slots and patch A6PCFG01",
    )
    p.add_argument(
        "--rom-name",
        help="fixed 8.3 .NES name inside /GAMES/ (single --rom only)",
    )
    p.add_argument(
        "--force", action="store_true", help="overwrite existing output image"
    )
    return p


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        specs = [parse_rom_spec(item) for item in args.rom]
        result = make_card(
            specs,
            args.output,
            size_mib=args.size_mib,
            dumper_slots=args.dumper_slots,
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
