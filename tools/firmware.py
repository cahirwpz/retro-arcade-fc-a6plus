"""Identify the reference SPI image and decode its sentinel-coded LCD tables.

The first command is Sleep Out, followed directly by MADCTL. Later commands
are prefixed by FE, and FF terminates the stream. The supported grammar is
the observed A6Plus sequence; it is not a general ST7789 disassembler.
"""

import hashlib
import zlib

import boards

_A6PLUS = boards.BOARDS["a6plus"]
REFERENCE_SHA1 = _A6PLUS.flash_sha1
ON_DIE_ROM_SHA1 = "eb2a0d4c79dc4c31bffed9ecdf0954765c19e9b1"
ON_DIE_ROM_BYTES = boards.ON_DIE_ROM_BYTES
LCD_OFFSETS = _A6PLUS.lcd_offsets
MENU_BANK_OFFSET = _A6PLUS.menu_bank_offset or 0x0F8000
MENU_BANK_BYTES = 0x4000
MENU_PTR_TABLE_OFFSET = 0x0401  # CPU $8401 inside $8000-$BFFF window
MENU_ENTRY_MIN_CPU = 0x8500
MENU_TITLE_MARKER = b"\x00\x84"
PRG_SIZE_BYTES = {
    0: 512 * 1024,
    1: 256 * 1024,
    2: 128 * 1024,
    3: 64 * 1024,
    4: 32 * 1024,
    5: 16 * 1024,
}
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


def identify(data: bytes, *, board: str | None = None) -> dict:
    sha1 = hashlib.sha1(data).hexdigest()
    detected = boards.detect_board(sha1)
    on_die = boards.identify_on_die_rom(data)
    if board is not None:
        target = boards.get_board(board)
        matches = sha1 == target.flash_sha1
    else:
        matches = detected is not None
    return {
        "bytes": len(data),
        "crc32": f"{zlib.crc32(data):08x}",
        "sha1": sha1,
        "sha256": hashlib.sha256(data).hexdigest(),
        "board": detected.id if detected is not None else None,
        "on_die_rom": on_die,
        "matches_reference": matches,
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


def decode_games(data: bytes, *, table_offset: int = MENU_BANK_OFFSET) -> list[dict]:
    """Decode built-in menu game descriptors from bank $3C/$3D ($8000-$BFFF)."""
    if table_offset < 0 or table_offset + MENU_BANK_BYTES > len(data):
        raise ValueError("menu game table outside the image")
    window = data[table_offset : table_offset + MENU_BANK_BYTES]
    games: list[dict] = []
    for idx in range(512):
        ptr_off = MENU_PTR_TABLE_OFFSET + idx * 2
        if ptr_off + 2 > len(window):
            break
        cpu_ptr = int.from_bytes(window[ptr_off : ptr_off + 2], "little")
        if not MENU_ENTRY_MIN_CPU <= cpu_ptr < 0xC000:
            break
        ent = cpu_ptr - 0x8000
        if ent + 9 > len(window):
            raise ValueError(f"truncated game descriptor #{idx} at ${cpu_ptr:04x}")
        cfg = window[ent : ent + 6]
        if window[ent + 6 : ent + 8] != MENU_TITLE_MARKER:
            raise ValueError(
                f"unexpected title marker in entry #{idx} at ${cpu_ptr:04x}"
            )
        try:
            nul = window.index(0, ent + 8)
        except ValueError as exc:
            raise ValueError(f"unterminated title in entry #{idx}") from exc
        raw_title = window[ent + 8 : nul]
        if not raw_title or any(b < 0x20 or b > 0x7E for b in raw_title):
            raise ValueError(f"non-ASCII title in entry #{idx} at ${cpu_ptr:04x}")
        ps = cfg[3] & 0x07
        if ps not in PRG_SIZE_BYTES:
            raise ValueError(f"unsupported PRG size code {ps} in entry #{idx}")
        outer = (cfg[1] + 0x11) & 0xFF
        prg_offset = ((outer >> 4) << 21) + (cfg[2] << 13)
        prg_bytes = PRG_SIZE_BYTES[ps]
        reset_vec: str | None = None
        if prg_offset + prg_bytes <= len(data):
            rst = int.from_bytes(
                data[prg_offset + prg_bytes - 4 : prg_offset + prg_bytes - 2], "little"
            )
            reset_vec = f"${rst:04x}"
        games.append(
            {
                "id": idx,
                "title": raw_title.decode("ascii"),
                "prg_offset": f"0x{prg_offset:06x}",
                "prg_end": f"0x{prg_offset + prg_bytes - 1:06x}",
                "prg_bytes": prg_bytes,
                "reset_vector": reset_vec,
                "cfg": cfg.hex(),
            }
        )
    if not games:
        raise ValueError(f"no built-in game entries found at {table_offset:#x}")
    return games


def format_games_tsv(games: list[dict]) -> str:
    """Format decoded built-in games as a tab-separated table."""
    lines = ["id\ttitle\tprg_offset\tprg_end\tprg_kib\treset_vector\tcfg"]
    for g in games:
        rst = g["reset_vector"] or ""
        lines.append(
            f"{g['id']}\t{g['title']}\t{g['prg_offset']}\t{g['prg_end']}"
            f"\t{g['prg_bytes'] // 1024}\t{rst}\t{g['cfg']}"
        )
    return "\n".join(lines) + "\n"
