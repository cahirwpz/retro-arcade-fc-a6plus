"""Strict, untrained iNES ROMs for the stock loader: legacy, or NES 2.0 VT369."""

from dataclasses import dataclass

MAGIC = b"NES\x1a"
HEADER_BYTES = 16
# Bytes 6-15 of the one accepted NES 2.0 header: mapper 256, 8 KiB WRAM, VT369
# console. The stock loader reads only bytes 4-6 (docs/boards/a6plus/sd-card.md).
VT369_TAIL = bytes.fromhex("000b01000700000a0000")


@dataclass(frozen=True)
class Rom:
    """Declared header and payload geometry; bytes are not retained."""

    header: bytes
    mapper: int
    prg_bytes: int
    chr_bytes: int

    @property
    def size(self) -> int:
        return HEADER_BYTES + self.prg_bytes + self.chr_bytes


def parse(header: bytes, size: int) -> Rom:
    """Reject other NES 2.0 headers, trainers, other modes and inexact sizes."""
    if len(header) != HEADER_BYTES or header[:4] != MAGIC:
        raise ValueError("not a standard iNES header")
    if not header[4]:
        raise ValueError("empty PRG ROM")
    if header[6:] == VT369_TAIL:
        mapper = 256
        if header[5]:
            raise ValueError("VT369 ROMs keep CHR inside PRG")
    else:
        if header[7] & 0x0F:
            raise ValueError("NES 2.0 is supported only with the VT369 header")
        if header[6] & 4:
            raise ValueError("trainers are unsupported")
        mapper = (header[6] >> 4) | (header[7] & 0xF0)
        if mapper not in (0, 4):
            raise ValueError(f"mapper {mapper} is outside the NROM/MMC3 scope")
    rom = Rom(header, mapper, header[4] * 16384, header[5] * 8192)
    if rom.size != size:
        raise ValueError(f"declared iNES size {rom.size} differs from file size {size}")
    return rom
