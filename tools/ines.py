"""Strict, untrained legacy iNES ROMs used by the stock-loader experiment."""

from dataclasses import dataclass

MAGIC = b"NES\x1a"
HEADER_BYTES = 16


@dataclass(frozen=True)
class Rom:
    """Declared legacy header and payload geometry; bytes are not retained."""

    header: bytes
    mapper: int
    prg_bytes: int
    chr_bytes: int

    @property
    def size(self) -> int:
        return HEADER_BYTES + self.prg_bytes + self.chr_bytes


def parse(header: bytes, size: int) -> Rom:
    """Reject NES 2.0, trainers, non-NES modes and non-exact payload sizes."""
    if len(header) != HEADER_BYTES or header[:4] != MAGIC:
        raise ValueError("not a standard iNES header")
    if header[7] & 0x0F:
        raise ValueError("NES 2.0, reserved flags and non-NES modes are unsupported")
    if header[6] & 4:
        raise ValueError("trainers are unsupported")
    if not header[4]:
        raise ValueError("empty PRG ROM")
    mapper = (header[6] >> 4) | (header[7] & 0xF0)
    if mapper not in (0, 4):
        raise ValueError(f"mapper {mapper} is outside the initial NROM/MMC3 scope")
    rom = Rom(header, mapper, header[4] * 16384, header[5] * 8192)
    if rom.size != size:
        raise ValueError(f"declared iNES size {rom.size} differs from file size {size}")
    return rom
