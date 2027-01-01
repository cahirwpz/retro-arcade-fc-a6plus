"""Recognize boards and VT369 on-die ROMs by the dumps in hwref/sources.toml."""

from __future__ import annotations

import functools
import hashlib
from dataclasses import dataclass

from vt369lib import paths, sources
from vt369lib.sources import ON_DIE_ROM_BYTES

SPU_ROM_BYTES = 2048
VT369_SPU_HALF_SHA256 = (
    "d88341a6111fcb5003df7d62ee151f30fdc45639f28204b3195396610a9684db"
)

DEFAULT_BOARD = "a6plus"


@dataclass(frozen=True)
class BoardProfile:
    id: str
    flash_sha1: str
    flash_bytes: int


@functools.cache
def known_boards() -> dict[str, BoardProfile]:
    """Consoles with a reference flash dump and maps in disasm/<id>/, by id."""
    maps = paths.REPO_ROOT / paths.DISASM
    found = {}
    for dump in sources.reference_dumps().values():
        board_id = dump["console"]["id"]
        if dump["part"] == "flash" and (maps / board_id).is_dir():
            found[board_id] = BoardProfile(board_id, dump["sha1"], dump["bytes"])
    return dict(sorted(found.items()))


def get_board(board_id: str) -> BoardProfile:
    """Return a known board or raise ValueError."""
    boards = known_boards()
    if board_id not in boards:
        known = ", ".join(boards)
        raise ValueError(f"unknown board '{board_id}'; known: {known}")
    return boards[board_id]


def detect_board(sha1: str) -> BoardProfile | None:
    """Identify a board from the SHA-1 digest of its reference flash dump."""
    return next((b for b in known_boards().values() if b.flash_sha1 == sha1), None)


def has_vt369_spu_rom(data: bytes) -> bool:
    """Return True if a 4 KiB dump carries the standard 2 KiB VT369 SPU ROM."""
    if len(data) != ON_DIE_ROM_BYTES:
        return False
    return hashlib.sha256(data[:SPU_ROM_BYTES]).hexdigest() == VT369_SPU_HALF_SHA256


def identify_on_die_rom(data: bytes) -> str | None:
    """Classify a 4 KiB VT369 on-die ROM dump by revision or shared SPU half."""
    if len(data) != ON_DIE_ROM_BYTES:
        return None
    sha1 = hashlib.sha1(data).hexdigest()
    for dump in sources.reference_dumps().values():
        if dump["part"] == "on_die_rom" and dump["sha1"] == sha1:
            return dump["console"]["internal_rom"]
    if has_vt369_spu_rom(data):
        return "vt369_spu_other"
    return None
