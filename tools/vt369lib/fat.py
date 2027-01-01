"""512-byte-sector FAT16/32 inspection, FAT16 image building, and safe file I/O.

Supports superfloppy images and primary MBR FAT partitions for reading,
and single-partition MBR + FAT16 image synthesis with contiguous short-name
files (root and single-level subdirectories). FAT12, GPT, exFAT, extended
partitions, and long-name-only lookup are out of scope.
"""

import contextlib
import os
import secrets
import stat
import struct
from collections.abc import Iterable, Iterator, Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import BinaryIO

SECTOR = 512
BOOT_SIG = b"\x55\xaa"
BOOT_SIG_OFF = 510
MBR_PART_OFF = 446
MBR_PART_SIZE = 16
FAT_PART_TYPES = {0x04, 0x06, 0x0B, 0x0C, 0x0E}
PART_TYPE_FAT16B = 0x06

DIRENT_SIZE = 32
DIRENT_DELETED = 0xE5
ATTR_VOLUME_ID = 0x08
ATTR_DIRECTORY = 0x10
ATTR_ARCHIVE = 0x20

FAT12_MAX_CLUSTERS = 4084
FAT16_MAX_CLUSTERS = 65524
FAT32_MAX_CLUSTERS = 0x0FFFFFEE
FAT16_RESERVED = 0xFFF0
FAT16_EOC = 0xFFF8
FAT16_END = 0xFFFF
FAT32_RESERVED = 0x0FFFFFF0
FAT32_EOC = 0x0FFFFFF8
FAT32_MASK = 0x0FFFFFFF

MEDIA_FIXED = 0xF8
DEFAULT_START_LBA = 63
DEFAULT_ROOT_ENTRIES = 512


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


def read_regular(path: Path) -> bytes:
    with open_regular(path) as stream:
        return read_at(stream, 0, regular_size(stream))


@contextlib.contextmanager
def atomic_output(output: Path, *, force: bool = False) -> Iterator[BinaryIO]:
    """Yield a writable stream and commit safely with fsync and rollback.

    When force is False, creates output exclusively (raising FileExistsError
    if it already exists) and removes it on error. When force is True, writes
    to a sibling temp file, fsyncs, and replaces output only after the block
    succeeds.
    """
    if output.exists():
        if not force:
            raise FileExistsError(f"output already exists: {output} (use --force)")
        if not output.is_file():
            raise ValueError(f"refusing to overwrite non-regular path: {output}")
    output.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive open() applies the umask in both modes, unlike mkstemp's 0600.
    target = (
        output.with_name(f".{output.name}.{secrets.token_hex(4)}.tmp")
        if force
        else output
    )
    stream = target.open("x+b")
    try:
        with stream:
            yield stream
            stream.flush()
            os.fsync(stream.fileno())
        if force:
            target.replace(output)
    except BaseException:
        target.unlink(missing_ok=True)
        raise


def write_text(output: Path, text: str, *, force: bool = False) -> None:
    with atomic_output(output, force=force) as stream:
        stream.write(text.encode("utf-8"))


def encode_short_name(part: str) -> bytes:
    """Validate and encode a single ASCII 8.3 directory component."""
    if not part or part in (".", ".."):
        raise ValueError("expected a short FAT name")
    name, dot, ext = part.upper().partition(".")
    if (
        not name
        or len(name) > 8
        or len(ext) > 3
        or "." in ext
        or (dot and not ext)
        or " " in name
        or " " in ext
    ):
        raise ValueError("only 8.3 FAT short names are supported")
    try:
        return (name.ljust(8) + ext.ljust(3)).encode("ascii")
    except UnicodeEncodeError as exc:
        raise ValueError("only ASCII short names are supported") from exc


def split_short_path(path: str) -> list[str]:
    """Split a FAT path into normalized uppercase 8.3 components."""
    parts = path.strip("/").split("/")
    if not parts or any(not p or p in (".", "..") for p in parts):
        raise ValueError("expected a short FAT path")
    for part in parts:
        encode_short_name(part)
    return [part.upper() for part in parts]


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
    def root_lba(self) -> int:
        return self.start_lba + self.reserved + self.fats * self.fat_sectors

    @property
    def data_lba(self) -> int:
        return self.root_lba + self.root_sectors

    def fat_lba(self, copy: int = 0) -> int:
        return self.start_lba + self.reserved + copy * self.fat_sectors

    def cluster_lba(self, cluster: int) -> int:
        return self.data_lba + (cluster - 2) * self.sectors_per_cluster


def parse_bpb(stream: BinaryIO, start: int, limit: int, disk_sectors: int) -> Geometry:
    if not 0 <= start < disk_sectors:
        raise ValueError("partition start outside image")
    b = read_at(stream, start * SECTOR, SECTOR)
    if b[BOOT_SIG_OFF:] != BOOT_SIG or b[0] not in (0xEB, 0xE9):
        raise ValueError("not a FAT boot sector")
    if u16(b, 11) != SECTOR:
        raise ValueError("only 512-byte FAT sectors are supported")
    spc, reserved, fats, root_entries = b[13], u16(b, 14), b[16], u16(b, 17)
    sectors = u16(b, 19) or u32(b, 32)
    fat16 = u16(b, 22)
    fat_sectors = fat16 or u32(b, 36)
    root_sectors = (root_entries * DIRENT_SIZE + SECTOR - 1) // SECTOR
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
    bits = (
        12
        if clusters <= FAT12_MAX_CLUSTERS
        else 16
        if clusters <= FAT16_MAX_CLUSTERS
        else 32
    )
    if bits == 12 or (bits == 16 and (not fat16 or not root_entries)):
        raise ValueError("only consistent FAT16/32 volumes are supported")
    if bits == 32 and (fat16 or root_entries or clusters > FAT32_MAX_CLUSTERS):
        raise ValueError("invalid FAT32 geometry")
    if (clusters + 2) * (bits // 8) > fat_sectors * SECTOR:
        raise ValueError("FAT too short for the declared cluster count")
    root_cluster = u32(b, 44) & FAT32_MASK if bits == 32 else 0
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
    if mbr[BOOT_SIG_OFF:] != BOOT_SIG:
        raise ValueError("no FAT boot sector or MBR signature")
    volumes = []
    for i in range(4):
        base = MBR_PART_OFF + i * MBR_PART_SIZE
        entry = mbr[base : base + MBR_PART_SIZE]
        start, count = u32(entry, 8), u32(entry, 12)
        if (
            entry[4] in FAT_PART_TYPES
            and start
            and count
            and start + count <= disk_sectors
        ):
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
        return self.g.cluster_lba(cluster) * SECTOR

    def fat_next(self, cluster: int) -> int:
        self.cluster_offset(cluster)
        width = self.g.bits // 8
        values = set()
        for index in self.g.active_fats:
            lba = self.g.fat_lba(index)
            value = int.from_bytes(
                read_at(self.stream, lba * SECTOR + cluster * width, width), "little"
            )
            values.add(value & FAT32_MASK if width == 4 else value)
        if len(values) != 1:
            raise ValueError("mirrored FAT copies disagree")
        return values.pop()

    def chain(self, start: int) -> Iterator[int]:
        seen = set()
        cluster = start
        eoc = FAT16_EOC if self.g.bits == 16 else FAT32_EOC
        reserved = FAT16_RESERVED if self.g.bits == 16 else FAT32_RESERVED
        while True:
            if cluster >= reserved or cluster in seen:
                raise ValueError("invalid or cyclic FAT chain")
            self.cluster_offset(cluster)
            seen.add(cluster)
            yield cluster
            cluster = self.fat_next(cluster)
            if cluster >= eoc:
                return

    def directory_blocks(self, start: int | None) -> Iterator[bytes]:
        if start is None and self.g.bits == 16:
            yield read_at(
                self.stream, self.g.root_lba * SECTOR, self.g.root_entries * DIRENT_SIZE
            )
        else:
            for cluster in self.chain(self.g.root_cluster if start is None else start):
                yield read_at(
                    self.stream, self.cluster_offset(cluster), self.g.cluster_bytes
                )

    def lookup(self, path: str) -> Entry:
        """Resolve only case-insensitive ASCII 8.3 directory entries."""
        parts = split_short_path(path)
        start = None
        for i, part in enumerate(parts):
            wanted = encode_short_name(part)
            entry = self._find(start, wanted)
            if i < len(parts) - 1 and not entry.directory:
                raise ValueError("an intermediate component is not a directory")
            start = entry.cluster
        return entry

    def _find(self, start: int | None, wanted: bytes) -> Entry:
        for block in self.directory_blocks(start):
            for pos in range(0, len(block), DIRENT_SIZE):
                raw = block[pos : pos + DIRENT_SIZE]
                if raw[0] == 0:
                    raise ValueError("FAT short path not found")
                if (
                    raw[0] == DIRENT_DELETED
                    or raw[11] & ATTR_VOLUME_ID
                    or raw[:11] != wanted
                ):
                    continue
                cluster = u16(raw, 26)
                if self.g.bits == 32:
                    cluster |= (u16(raw, 20) & 0x0FFF) << 16
                return Entry(cluster, u32(raw, 28), bool(raw[11] & ATTR_DIRECTORY))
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


# --- FAT16 MBR image builder ---


@dataclass(frozen=True)
class AllocatedFile:
    path: str
    directory: str | None
    name: str
    start_cluster: int
    cluster_count: int
    lba: int
    size: int


@dataclass(frozen=True)
class Fat16Layout:
    disk_sectors: int
    geometry: Geometry
    directories: dict[str, int]
    files: dict[str, AllocatedFile]


def choose_fat16_geometry(
    part_sectors: int,
    *,
    start_lba: int = DEFAULT_START_LBA,
    root_entries: int = DEFAULT_ROOT_ENTRIES,
) -> Geometry:
    """Select a valid FAT16 Geometry for part_sectors, preferring 4 KiB+ clusters."""
    reserved = 1
    fats = 2
    root_sectors = (root_entries * DIRENT_SIZE + SECTOR - 1) // SECTOR
    # Prefer 4 KiB+ clusters for real SD cards; allow smaller spc for tiny test images.
    for spc in (8, 16, 32, 64, 128, 4, 2, 1):
        est_clusters = (part_sectors - reserved - root_sectors) // spc
        if est_clusters <= FAT12_MAX_CLUSTERS:
            continue
        fat_sectors = ((est_clusters + 2) * 2 + SECTOR - 1) // SECTOR
        data_sectors = part_sectors - reserved - fats * fat_sectors - root_sectors
        if data_sectors <= 0:
            continue
        clusters = data_sectors // spc
        if (
            FAT12_MAX_CLUSTERS < clusters <= FAT16_MAX_CLUSTERS
            and (clusters + 2) * 2 <= fat_sectors * SECTOR
        ):
            return Geometry(
                start_lba=start_lba,
                sectors=part_sectors,
                sectors_per_cluster=spc,
                reserved=reserved,
                fats=fats,
                fat_sectors=fat_sectors,
                root_entries=root_entries,
                root_sectors=root_sectors,
                root_cluster=0,
                clusters=clusters,
                bits=16,
                active_fats=(0, 1),
            )
    raise ValueError("image size cannot form a valid FAT16 volume (try --size-mib 32)")


def plan_fat16(
    disk_sectors: int,
    file_specs: Sequence[tuple[str, int]],
    *,
    start_lba: int = DEFAULT_START_LBA,
    root_entries: int = DEFAULT_ROOT_ENTRIES,
) -> Fat16Layout:
    """Allocate contiguous clusters for root and 1-level subdirectory files."""
    if disk_sectors <= start_lba + FAT12_MAX_CLUSTERS + 116:
        raise ValueError("image size too small for an MBR + FAT16 volume")
    geom = choose_fat16_geometry(
        disk_sectors - start_lba, start_lba=start_lba, root_entries=root_entries
    )
    parsed: list[tuple[str, str | None, str, int]] = []
    seen_paths: set[str] = set()
    dir_names: list[str] = []
    for raw_path, size in file_specs:
        if size <= 0:
            raise ValueError(f"FAT file size must be positive: {raw_path}")
        parts = split_short_path(raw_path)
        if len(parts) > 2:
            raise ValueError(
                f"FAT16 builder supports at most one directory level: {raw_path}"
            )
        norm = "/" + "/".join(parts)
        if norm in seen_paths:
            raise ValueError(f"duplicate FAT path: {norm}")
        seen_paths.add(norm)
        parent, name = (parts[0], parts[1]) if len(parts) == 2 else (None, parts[0])
        if parent is not None and parent not in dir_names:
            dir_names.append(parent)
        parsed.append((norm, parent, name, size))

    next_cluster = 2
    directories: dict[str, int] = {}
    for dname in dir_names:
        directories[dname] = next_cluster
        next_cluster += 1

    files: dict[str, AllocatedFile] = {}
    for norm, parent, name, size in parsed:
        count = (size + geom.cluster_bytes - 1) // geom.cluster_bytes
        files[norm] = AllocatedFile(
            path=norm,
            directory=parent,
            name=name,
            start_cluster=next_cluster,
            cluster_count=count,
            lba=geom.cluster_lba(next_cluster),
            size=size,
        )
        next_cluster += count

    used_clusters = next_cluster - 2
    if used_clusters > geom.clusters:
        raise ValueError("card image too small for planned FAT16 files")

    max_subdir_entries = geom.cluster_bytes // DIRENT_SIZE - 2
    for dname in dir_names:
        count = sum(1 for f in files.values() if f.directory == dname)
        if count > max_subdir_entries:
            raise ValueError(f"too many entries in /{dname} for one cluster")
    root_count = len(dir_names) + sum(1 for f in files.values() if f.directory is None)
    if root_count > geom.root_entries:
        raise ValueError("too many root directory entries for FAT16 volume")

    return Fat16Layout(
        disk_sectors=disk_sectors,
        geometry=geom,
        directories=directories,
        files=files,
    )


def _pack_dirent(raw_name: bytes, attr: int, cluster: int, size: int) -> bytes:
    ent = bytearray(DIRENT_SIZE)
    ent[0:11] = raw_name
    ent[11] = attr
    struct.pack_into("<H", ent, 26, cluster & 0xFFFF)
    struct.pack_into("<I", ent, 28, size)
    return bytes(ent)


def _build_mbr(start_lba: int, part_sectors: int) -> bytes:
    mbr = bytearray(SECTOR)
    mbr[MBR_PART_OFF + 1 : MBR_PART_OFF + 4] = b"\x01\x01\x00"
    mbr[MBR_PART_OFF + 4] = PART_TYPE_FAT16B
    mbr[MBR_PART_OFF + 5 : MBR_PART_OFF + 8] = b"\xfe\xff\xff"
    struct.pack_into("<II", mbr, MBR_PART_OFF + 8, start_lba, part_sectors)
    mbr[BOOT_SIG_OFF : BOOT_SIG_OFF + 2] = BOOT_SIG
    return bytes(mbr)


def _build_fat16_vbr(
    geom: Geometry,
    *,
    oem_name: bytes,
    volume_label: bytes,
    volume_id: int,
) -> bytes:
    vbr = bytearray(SECTOR)
    vbr[0:3] = b"\xeb\x3c\x90"
    vbr[3:11] = oem_name.ljust(8)[:8]
    struct.pack_into(
        "<HBHBH",
        vbr,
        11,
        SECTOR,
        geom.sectors_per_cluster,
        geom.reserved,
        geom.fats,
        geom.root_entries,
    )
    if geom.sectors <= 0xFFFF:
        struct.pack_into("<H", vbr, 19, geom.sectors)
    else:
        struct.pack_into("<I", vbr, 32, geom.sectors)
    vbr[21] = MEDIA_FIXED
    struct.pack_into("<HHH", vbr, 22, geom.fat_sectors, 63, 255)
    struct.pack_into("<I", vbr, 28, geom.start_lba)
    vbr[36] = 0x80
    vbr[38] = 0x29
    struct.pack_into("<I", vbr, 39, volume_id)
    vbr[43:54] = volume_label.ljust(11)[:11]
    vbr[54:62] = b"FAT16   "
    vbr[BOOT_SIG_OFF : BOOT_SIG_OFF + 2] = BOOT_SIG
    return bytes(vbr)


def _build_fat16_table(geom: Geometry, chains: Iterable[tuple[int, int]]) -> bytes:
    fat = bytearray(geom.fat_sectors * SECTOR)
    struct.pack_into("<HH", fat, 0, 0xFF00 | MEDIA_FIXED, FAT16_END)
    for start, count in chains:
        for i in range(count):
            cluster = start + i
            nxt = FAT16_END if i == count - 1 else cluster + 1
            struct.pack_into("<H", fat, cluster * 2, nxt)
    return bytes(fat)


def write_fat16_image(
    stream: BinaryIO,
    layout: Fat16Layout,
    payloads: dict[str, bytes | bytearray],
    *,
    oem_name: bytes = b"A6PLUS  ",
    volume_label: bytes = b"A6PLUS DUMP",
    volume_id: int = 0xA6369001,
) -> dict[str, dict]:
    """Write MBR, FAT16 structures, and file payloads, then self-verify."""
    geom = layout.geometry
    for path, data in payloads.items():
        if path not in layout.files:
            raise ValueError(f"payload provided for unplanned path: {path}")
        if len(data) > layout.files[path].size:
            raise ValueError(f"payload exceeds allocated size for {path}")

    chains: list[tuple[int, int]] = [(c, 1) for c in layout.directories.values()]
    chains.extend((f.start_cluster, f.cluster_count) for f in layout.files.values())

    mbr = _build_mbr(geom.start_lba, geom.sectors)
    vbr = _build_fat16_vbr(
        geom, oem_name=oem_name, volume_label=volume_label, volume_id=volume_id
    )
    fat_table = _build_fat16_table(geom, chains)

    root_dir = bytearray(geom.root_sectors * SECTOR)
    pos = 0
    for dname, cluster in layout.directories.items():
        root_dir[pos : pos + DIRENT_SIZE] = _pack_dirent(
            encode_short_name(dname), ATTR_DIRECTORY, cluster, 0
        )
        pos += DIRENT_SIZE
    for alloc in layout.files.values():
        if alloc.directory is None:
            root_dir[pos : pos + DIRENT_SIZE] = _pack_dirent(
                encode_short_name(alloc.name),
                ATTR_ARCHIVE,
                alloc.start_cluster,
                alloc.size,
            )
            pos += DIRENT_SIZE

    subdirs: dict[int, bytes] = {}
    for dname, cluster in layout.directories.items():
        buf = bytearray(geom.cluster_bytes)
        buf[0:DIRENT_SIZE] = _pack_dirent(b".          ", ATTR_DIRECTORY, cluster, 0)
        buf[DIRENT_SIZE : 2 * DIRENT_SIZE] = _pack_dirent(
            b"..         ", ATTR_DIRECTORY, 0, 0
        )
        spos = 2 * DIRENT_SIZE
        for alloc in layout.files.values():
            if alloc.directory == dname:
                buf[spos : spos + DIRENT_SIZE] = _pack_dirent(
                    encode_short_name(alloc.name),
                    ATTR_ARCHIVE,
                    alloc.start_cluster,
                    alloc.size,
                )
                spos += DIRENT_SIZE
        subdirs[cluster] = bytes(buf)

    stream.truncate(layout.disk_sectors * SECTOR)
    stream.seek(0)
    stream.write(mbr)
    stream.seek(geom.start_lba * SECTOR)
    stream.write(vbr)
    for copy in range(geom.fats):
        stream.seek(geom.fat_lba(copy) * SECTOR)
        stream.write(fat_table)
    stream.seek(geom.root_lba * SECTOR)
    stream.write(root_dir)
    for cluster, buf in subdirs.items():
        stream.seek(geom.cluster_lba(cluster) * SECTOR)
        stream.write(buf)
    for path, alloc in layout.files.items():
        data = payloads.get(path)
        if data:
            stream.seek(alloc.lba * SECTOR)
            stream.write(data)
    stream.flush()

    return verify_layout(stream, layout)


def verify_layout(stream: BinaryIO, layout: Fat16Layout) -> dict[str, dict]:
    """Verify every planned file in stream using the read-only Volume parser."""
    vol = Volume(stream)
    files_meta: dict[str, dict] = {}
    for path, alloc in layout.files.items():
        ent = vol.lookup(path)
        off, contiguous = vol.extent(ent)
        if not contiguous or off != alloc.lba * SECTOR or ent.size != alloc.size:
            raise ValueError(f"card verification failed for {path}")
        files_meta[path] = {
            "lba": alloc.lba,
            "offset": f"{off:#x}",
            "bytes": ent.size,
            "contiguous": contiguous,
        }
    return files_meta
