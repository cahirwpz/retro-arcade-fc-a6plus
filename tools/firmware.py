"""Identify the reference SPI image and decode its sentinel-coded LCD tables.

The first command is Sleep Out, followed directly by MADCTL. Later commands
are prefixed by FE, and FF terminates the stream. The supported grammar is
the observed A6Plus sequence; it is not a general ST7789 disassembler.
"""

import hashlib
import zlib

REFERENCE_SHA1 = "eed64d7b022a1274892992ec53d41f189679ebd3"
LCD_OFFSETS = (0x07C263, 0x0FE5B7)
COMMANDS = (
    (0x11, 0, "sleep out"),
    (0x36, 1, "MADCTL"),
    (0x3A, 1, "COLMOD"),
    (0xB2, 5, "porch"),
    (0xB7, 1, "gate"),
    (0xBB, 1, "VCOM"),
    (0xC0, 1, "LCM"),
    (0xC2, 1, "VDV/VRH enable"),
    (0xC3, 1, "VRH"),
    (0xC4, 1, "VDV"),
    (0xC6, 1, "frame rate"),
    (0xD0, 2, "power"),
    (0xD6, 1, "gate setting"),
    (0xE0, 14, "positive gamma"),
    (0xE1, 14, "negative gamma"),
    (0x2A, 4, "column range"),
    (0x2B, 4, "row range"),
    (0x29, 0, "display on"),
    (0x2C, 0, "memory write"),
)


def identify(data: bytes) -> dict:
    sha1 = hashlib.sha1(data).hexdigest()
    return {
        "bytes": len(data),
        "crc32": f"{zlib.crc32(data):08x}",
        "sha1": sha1,
        "sha256": hashlib.sha256(data).hexdigest(),
        "matches_reference": sha1 == REFERENCE_SHA1,
    }


def decode(data: bytes, offset: int) -> list[dict]:
    """Decode a validated sequence; reject truncation or changed grammar."""
    if not 0 <= offset < len(data):
        raise ValueError("LCD offset outside the image")
    records = []
    pos = offset
    for i, (command, count, label) in enumerate(COMMANDS):
        if i >= 2:
            if data[pos : pos + 1] != b"\xfe":
                raise ValueError(f"missing LCD command marker at {pos:#x}")
            pos += 1
        if data[pos : pos + 1] != bytes([command]):
            raise ValueError(f"expected LCD command {command:02x} at {pos:#x}")
        end = pos + 1 + count
        params = data[pos + 1 : end]
        if len(params) != count or any(x in (0xFE, 0xFF) for x in params):
            raise ValueError(f"invalid LCD parameter stream at {pos:#x}")
        records.append(
            {
                "offset": f"0x{pos:06x}",
                "command": f"{command:02x}",
                "params": params.hex(" "),
                "meaning": label,
            }
        )
        pos = end
    if data[pos : pos + 1] != b"\xff":
        raise ValueError(f"missing end marker at {pos:#x}")
    return records
