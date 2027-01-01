"""Safe copy-based ROM injection into existing FAT16/32 card images.

Built on top of fat.py for 512-byte-sector FAT16/32 lookup and allocation
checks. Requires a regular image, a contiguous exact-length target file,
and identical legacy iNES headers. Never modifies the source or the FAT.
"""

import shutil
from pathlib import Path

from vt369lib import fat, ines


def inject(
    source: Path,
    path: str,
    replacement: Path,
    output: Path,
    start_lba: int | None = None,
    expected_offset: int | None = None,
) -> dict:
    """Write a new image, replacing only the existing file's iNES payload."""
    with fat.open_regular(replacement) as new:
        size = fat.regular_size(new)
        rom = ines.parse(fat.read_at(new, 0, ines.HEADER_BYTES), size)
        payload = fat.read_at(new, ines.HEADER_BYTES, rom.size - ines.HEADER_BYTES)
    with fat.open_regular(source) as src:
        source_size = fat.regular_size(src)
        volume = fat.Volume(src, start_lba)
        entry = volume.lookup(path)
        offset, contiguous = volume.extent(entry)
        if not contiguous:
            raise ValueError(
                "refusing fragmented target; no FAT writes are implemented"
            )
        if expected_offset is not None and expected_offset != offset:
            raise ValueError("target offset differs from expected reference")
        original = ines.parse(fat.read_at(src, offset, ines.HEADER_BYTES), entry.size)
        if original.header != rom.header:
            raise ValueError("replacement iNES header must exactly match the target")
        before = fat.read_at(src, offset, entry.size)
        src.seek(0)
        with fat.atomic_output(output, force=False) as dst:
            shutil.copyfileobj(src, dst, length=1024 * 1024)
            if (
                dst.tell() != source_size
                or fat.read_at(dst, offset, entry.size) != before
            ):
                raise ValueError("source changed while copying")
            dst.seek(offset + ines.HEADER_BYTES)
            dst.write(payload)
            dst.flush()
            if fat.read_at(dst, offset, entry.size) != original.header + payload:
                raise ValueError("output verification failed")
    return {"output": str(output), "file_offset": f"{offset:#x}", "bytes": entry.size}
