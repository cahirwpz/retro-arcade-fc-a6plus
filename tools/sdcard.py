"""Read-only, 512-byte-sector FAT16/32 inspection for short-name ROM files.

Supports superfloppy images and primary MBR FAT partitions. FAT12, GPT,
exFAT, extended partitions and long-name-only lookup are out of scope.
The injector requires a regular image, a contiguous exact-length chain,
and identical untrained legacy iNES headers. It never writes the FAT.
"""

import os
import shutil
import stat
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

import ines

SECTOR = 512
FAT_TYPES = {0x04, 0x06, 0x0B, 0x0C, 0x0E}


def u16(data: bytes, offset: int) -> int:
    return struct.unpack_from("<H", data, offset)[0]


def u32(data: bytes, offset: int) -> int:
    return struct.unpack_from("<I", data, offset)[0]


def open_regular(path: Path) -> BinaryIO:
    """Read only regular files; check again after opening."""
    if not path.is_file():
        raise ValueError(f"not a regular input file: {path}")
    stream = path.open("rb")
    try:
        regular_size(stream)
    except BaseException:
        stream.close()
        raise
    return stream


def regular_size(stream: BinaryIO) -> int:
    mode = os.fstat(stream.fileno())
    if not stat.S_ISREG(mode.st_mode):
        raise ValueError("only regular image files are supported (no block devices)")
    return mode.st_size


def read_at(stream: BinaryIO, offset: int, count: int) -> bytes:
    if offset < 0 or count < 0:
        raise ValueError("negative image range")
    stream.seek(offset)
    data = stream.read(count)
    if len(data) != count:
        raise ValueError(f"truncated image at byte {offset:#x}")
    return data


@dataclass(frozen=True)
class Geometry:
    start_lba: int
    sectors: int
    sectors_per_cluster: int
    reserved: int
    fats: int
    fat_sectors: int
    root_entries: int
    root_sectors: int
    root_cluster: int
    clusters: int
    bits: int
    active_fats: tuple[int, ...]

    @property
    def cluster_bytes(self) -> int:
        return self.sectors_per_cluster * SECTOR

    @property
    def data_lba(self) -> int:
        return (
            self.start_lba
            + self.reserved
            + self.fats * self.fat_sectors
            + self.root_sectors
        )


def parse_bpb(stream: BinaryIO, start: int, limit: int, disk_sectors: int) -> Geometry:
    if not 0 <= start < disk_sectors:
        raise ValueError("partition start outside image")
    b = read_at(stream, start * SECTOR, SECTOR)
    if b[510:] != b"\x55\xaa" or b[0] not in (0xEB, 0xE9):
        raise ValueError("not a FAT boot sector")
    if u16(b, 11) != SECTOR:
        raise ValueError("only 512-byte FAT sectors are supported")
    spc, reserved, fats, root_entries = b[13], u16(b, 14), b[16], u16(b, 17)
    sectors = u16(b, 19) or u32(b, 32)
    fat16 = u16(b, 22)
    fat_sectors = fat16 or u32(b, 36)
    root_sectors = (root_entries * 32 + SECTOR - 1) // SECTOR
    if not spc or spc > 128 or spc & (spc - 1) or not reserved or fats not in (1, 2):
        raise ValueError("invalid FAT geometry")
    data_start = reserved + fats * fat_sectors + root_sectors
    if (
        not fat_sectors
        or not data_start < sectors <= limit
        or start + sectors > disk_sectors
    ):
        raise ValueError("invalid or truncated FAT volume")
    clusters = (sectors - data_start) // spc
    bits = 12 if clusters < 4085 else 16 if clusters < 65525 else 32
    if bits == 12 or (bits == 16 and (not fat16 or not root_entries)):
        raise ValueError("only consistent FAT16/32 volumes are supported")
    if bits == 32 and (fat16 or root_entries or clusters > 0x0FFFFFEE):
        raise ValueError("invalid FAT32 geometry")
    if (clusters + 2) * (bits // 8) > fat_sectors * SECTOR:
        raise ValueError("FAT too short for the declared cluster count")
    root_cluster = u32(b, 44) & 0x0FFFFFFF if bits == 32 else 0
    if bits == 32 and not 2 <= root_cluster <= clusters + 1:
        raise ValueError("invalid FAT32 root cluster")
    ext_flags = u16(b, 40) if bits == 32 else 0
    active_fats = (ext_flags & 0xF,) if ext_flags & 0x80 else tuple(range(fats))
    if any(n >= fats for n in active_fats):
        raise ValueError("invalid active FAT index")
    return Geometry(
        start,
        sectors,
        spc,
        reserved,
        fats,
        fat_sectors,
        root_entries,
        root_sectors,
        root_cluster,
        clusters,
        bits,
        active_fats,
    )


def detect(stream: BinaryIO, start_lba: int | None = None) -> Geometry:
    size = regular_size(stream)
    if size < SECTOR or size % SECTOR:
        raise ValueError("raw image must contain whole 512-byte sectors")
    disk_sectors = size // SECTOR
    if start_lba is not None:
        return parse_bpb(stream, start_lba, disk_sectors - start_lba, disk_sectors)
    try:
        return parse_bpb(stream, 0, disk_sectors, disk_sectors)
    except ValueError:
        pass
    mbr = read_at(stream, 0, SECTOR)
    if mbr[510:] != b"\x55\xaa":
        raise ValueError("no FAT boot sector or MBR signature")
    volumes = []
    for i in range(4):
        entry = mbr[446 + i * 16 : 462 + i * 16]
        start, count = u32(entry, 8), u32(entry, 12)
        if entry[4] in FAT_TYPES and start and count and start + count <= disk_sectors:
            volumes.append(parse_bpb(stream, start, count, disk_sectors))
    if len(volumes) != 1:
        raise ValueError("expected one primary FAT volume; specify --start-lba")
    return volumes[0]


@dataclass(frozen=True)
class Entry:
    cluster: int
    size: int
    directory: bool


class Volume:
    """Use one detected FAT volume without modifying it."""

    def __init__(self, stream: BinaryIO, start_lba: int | None = None):
        self.stream = stream
        self.g = detect(stream, start_lba)

    def cluster_offset(self, cluster: int) -> int:
        if not 2 <= cluster <= self.g.clusters + 1:
            raise ValueError(f"cluster outside data region: {cluster:#x}")
        return (self.g.data_lba + (cluster - 2) * self.g.sectors_per_cluster) * SECTOR

    def fat_next(self, cluster: int) -> int:
        self.cluster_offset(cluster)
        width = self.g.bits // 8
        values = set()
        for index in self.g.active_fats:
            lba = self.g.start_lba + self.g.reserved + index * self.g.fat_sectors
            value = int.from_bytes(
                read_at(self.stream, lba * SECTOR + cluster * width, width), "little"
            )
            values.add(value & 0x0FFFFFFF if width == 4 else value)
        if len(values) != 1:
            raise ValueError("mirrored FAT copies disagree")
        return values.pop()

    def chain(self, start: int):
        seen = set()
        cluster = start
        eoc = 0xFFF8 if self.g.bits == 16 else 0x0FFFFFF8
        reserved = 0xFFF0 if self.g.bits == 16 else 0x0FFFFFF0
        while True:
            if cluster >= reserved or cluster in seen:
                raise ValueError("invalid or cyclic FAT chain")
            self.cluster_offset(cluster)
            seen.add(cluster)
            yield cluster
            cluster = self.fat_next(cluster)
            if cluster >= eoc:
                return

    def directory_blocks(self, start: int | None):
        if start is None and self.g.bits == 16:
            lba = self.g.start_lba + self.g.reserved + self.g.fats * self.g.fat_sectors
            yield read_at(self.stream, lba * SECTOR, self.g.root_entries * 32)
        else:
            for cluster in self.chain(self.g.root_cluster if start is None else start):
                yield read_at(
                    self.stream, self.cluster_offset(cluster), self.g.cluster_bytes
                )

    def lookup(self, path: str) -> Entry:
        """Resolve only case-insensitive ASCII 8.3 directory entries."""
        parts = path.strip("/").split("/")
        if not parts or any(not p or p in (".", "..") for p in parts):
            raise ValueError("expected a short FAT path")
        start = None
        for i, part in enumerate(parts):
            name, dot, ext = part.upper().partition(".")
            if (
                not name
                or len(name) > 8
                or len(ext) > 3
                or "." in ext
                or (dot and not ext)
            ):
                raise ValueError("only 8.3 FAT short names are supported")
            try:
                wanted = (name.ljust(8) + ext.ljust(3)).encode("ascii")
            except UnicodeEncodeError as exc:
                raise ValueError("only ASCII short names are supported") from exc
            entry = self._find(start, wanted)
            if i < len(parts) - 1 and not entry.directory:
                raise ValueError("an intermediate component is not a directory")
            start = entry.cluster
        return entry

    def _find(self, start: int | None, wanted: bytes) -> Entry:
        for block in self.directory_blocks(start):
            for pos in range(0, len(block), 32):
                raw = block[pos : pos + 32]
                if raw[0] == 0:
                    raise ValueError("FAT short path not found")
                if raw[0] == 0xE5 or raw[11] & 8 or raw[:11] != wanted:
                    continue
                cluster = u16(raw, 26)
                if self.g.bits == 32:
                    cluster |= (u16(raw, 20) & 0x0FFF) << 16
                return Entry(cluster, u32(raw, 28), bool(raw[11] & 16))
        raise ValueError("FAT short path not found")

    def extent(self, entry: Entry) -> tuple[int, bool]:
        """Validate exact-length allocation and return byte offset/contiguity."""
        if entry.directory or entry.size < 1:
            raise ValueError("expected a nonempty regular FAT file")
        required = (entry.size + self.g.cluster_bytes - 1) // self.g.cluster_bytes
        if required > self.g.clusters:
            raise ValueError("FAT file exceeds volume")
        count = 0
        contiguous = True
        for cluster in self.chain(entry.cluster):
            contiguous &= cluster == entry.cluster + count
            count += 1
            if count > required:
                raise ValueError("FAT chain longer than file allocation")
        if count != required:
            raise ValueError("FAT chain shorter than file allocation")
        return self.cluster_offset(entry.cluster), contiguous


def inject(
    source: Path,
    path: str,
    replacement: Path,
    output: Path,
    start_lba: int | None = None,
    expected_offset: int | None = None,
) -> dict:
    """Write a new image, replacing only the existing file's iNES payload."""
    with open_regular(replacement) as new:
        size = regular_size(new)
        rom = ines.parse(read_at(new, 0, ines.HEADER_BYTES), size)
        payload = read_at(new, ines.HEADER_BYTES, rom.size - ines.HEADER_BYTES)
    with open_regular(source) as src:
        source_size = regular_size(src)
        volume = Volume(src, start_lba)
        entry = volume.lookup(path)
        offset, contiguous = volume.extent(entry)
        if not contiguous:
            raise ValueError(
                "refusing fragmented target; no FAT writes are implemented"
            )
        if expected_offset is not None and expected_offset != offset:
            raise ValueError("target offset differs from expected reference")
        original = ines.parse(read_at(src, offset, ines.HEADER_BYTES), entry.size)
        if original.header != rom.header:
            raise ValueError("replacement iNES header must exactly match the target")
        before = read_at(src, offset, entry.size)
        src.seek(0)
        # Exclusive creation protects existing files and the input itself.
        dst = output.open("x+b")
        try:
            with dst:
                shutil.copyfileobj(src, dst, length=1024 * 1024)
                if (
                    dst.tell() != source_size
                    or read_at(dst, offset, entry.size) != before
                ):
                    raise ValueError("source changed while copying")
                dst.seek(offset + ines.HEADER_BYTES)
                dst.write(payload)
                dst.flush()
                if read_at(dst, offset, entry.size) != original.header + payload:
                    raise ValueError("output verification failed")
                os.fsync(dst.fileno())
        except BaseException:
            output.unlink()
            raise
    return {"output": str(output), "file_offset": f"{offset:#x}", "bytes": entry.size}
