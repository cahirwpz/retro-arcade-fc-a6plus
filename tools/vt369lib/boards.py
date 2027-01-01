"""Board profiles and VT369 on-die ROM identification for multi-board tools."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass

from vt369lib import sources
from vt369lib.sources import ON_DIE_ROM_BYTES

SPU_ROM_BYTES = 2048
VT369_SPU_HALF_SHA256 = (
    "d88341a6111fcb5003df7d62ee151f30fdc45639f28204b3195396610a9684db"
)

# SHA-1 of the revisions that hwref/sources.toml does not list as a dump
ON_DIE_ROMS: dict[str, str] = {
    "39d674d965818922aad5993e9499170d3ebc43bf": "vt369_std",
    "4f338e5ef87a66601014ad726cfefefbc20dc4be": "vt369_swap_d5_d6",
}

DEFAULT_BOARD = "a6plus"


@dataclass(frozen=True)
class BoardProfile:
    id: str
    name: str
    lcd_offsets: tuple[int, ...] = ()
    menu_bank_offset: int | None = None

    def _flash(self) -> dict:
        dumps = sources.reference_dumps().values()
        return next(
            d for d in dumps if d["part"] == "flash" and d["console"]["id"] == self.id
        )

    @property
    def flash_sha1(self) -> str:
        return self._flash()["sha1"]

    @property
    def flash_bytes(self) -> int:
        return self._flash()["bytes"]

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "name": self.name,
            "flash_bytes": self.flash_bytes,
            "flash_sha1": self.flash_sha1,
            "lcd_offsets": [f"{o:#x}" for o in self.lcd_offsets],
            "menu_bank_offset": (
                f"{self.menu_bank_offset:#x}"
                if self.menu_bank_offset is not None
                else None
            ),
        }


BOARDS: dict[str, BoardProfile] = {
    "a6plus": BoardProfile(
        id="a6plus",
        name="Retro Arcade FC A6Plus",
        lcd_offsets=(0x07C263, 0x0FE5B7),
        menu_bank_offset=0x0F8000,
    ),
    "gb50_150": BoardProfile(
        id="gb50_150",
        name="GB-50 Retro Station Pocket System",
    ),
    "240in1ar": BoardProfile(
        id="240in1ar",
        name="VT369 board with touch panel and parallel flash",
    ),
    "36pcase": BoardProfile(
        id="36pcase",
        name="VT369 SPI multicart",
    ),
    "rtvgc300": BoardProfile(
        id="rtvgc300",
        name="VT389 board with parallel flash",
    ),
}


def get_board(board_id: str) -> BoardProfile:
    """Return a registered board profile or raise ValueError."""
    if board_id not in BOARDS:
        known = ", ".join(sorted(BOARDS))
        raise ValueError(f"unknown board '{board_id}'; known: {known}")
    return BOARDS[board_id]


def detect_board(sha1: str) -> BoardProfile | None:
    """Identify a board profile from its reference flash SHA-1 digest."""
    for profile in BOARDS.values():
        if profile.flash_sha1 == sha1:
            return profile
    return None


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
    if sha1 in ON_DIE_ROMS:
        return ON_DIE_ROMS[sha1]
    for dump in sources.reference_dumps().values():
        if dump["part"] == "on_die_rom" and dump["sha1"] == sha1:
            return dump["console"]["internal_rom"]
    if has_vt369_spu_rom(data):
        return "vt369_spu_other"
    return None
