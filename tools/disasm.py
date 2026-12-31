"""Run da65 against tracked segment .info maps without modifying source dumps.

Each tracked .info file under disasm/ defines GLOBAL bounds (STARTADDR,
INPUTOFFS, INPUTSIZE), LABEL/RANGE entries, and shared .inc symbol files via
ASMINC. The module also provides static .info validation and listing linting
to catch misaligned labels and unsplit inline data tables.

da65 has no VT3xx SPU support. Maps with CPU "vt3xx_spu" run da65 on a
temporary copy in which each SPU opcode is replaced by a 6502 opcode of the
same length; the listing then gets the real bytes and spu_hw.inc macro names.
"""

import hashlib
import itertools
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass
from pathlib import Path

import boards
import consoles
import fat

REPO_ROOT = Path(__file__).resolve().parent.parent
DISASM_DIR = REPO_ROOT / "disasm"
VT369_DISASM_DIR = DISASM_DIR / "vt369"
REFERENCE_FLASH_BYTES = boards.BOARDS["a6plus"].flash_bytes

SPU_CPU = "vt3xx_spu"
# SPU opcode: (6502 stand-in with the same length and operand, macro name)
_SPU_OPCODES = {
    0x34: (0xEA, "spu_plx"),
    0x3C: (0xEA, "spu_ply"),
    0x5A: (0xEA, "spu_setdbk"),
    0x62: (0x6D, "spu_adcx"),
    0x7A: (0xEA, "spu_getdbk"),
    0x80: (0x50, "spu_bra"),
    0xA7: (0xB1, "spu_ldabank_idy"),
    0xB7: (0xB9, "spu_ldabank_aby"),
    0xBF: (0xBD, "spu_ldabank_abx"),
    0xC2: (0xEA, "spu_phx"),
    0xD2: (0xEA, "spu_phy"),
}
# Documented 6502 opcodes longer than one byte; da65 emits the rest as one byte.
_TWO_BYTES = frozenset(
    bytes.fromhex(
        "0105060910111516212425262930313536414546495051555661656669707175"
        "76818485869091949596a0a1a2a4a5a6a9b0b1b4b5b6c0c1c4c5c6c9d0d1d5d6"
        "e0e1e4e5e6e9f0f1f5f6"
    )
)
_THREE_BYTES = frozenset(
    bytes.fromhex(
        "0d0e191d1e202c2d2e393d3e4c4d4e595d5e6c6d6e797d7e8c8d8e999dacadae"
        "b9bcbdbecccdced9dddeecedeef9fdfe"
    )
)

_GLOBAL_RE = re.compile(r"\bGLOBAL\s*\{([^}]*)\}\s*;", re.IGNORECASE | re.DOTALL)
_ASMINC_RE = re.compile(
    r'\bASMINC\s*\{[^}]*\bFILE\s+"([^"]+)"[^}]*\}\s*;', re.IGNORECASE | re.DOTALL
)
_RANGE_RE = re.compile(r"\bRANGE\s*\{([^}]*)\}\s*;", re.IGNORECASE | re.DOTALL)
_LABEL_RE = re.compile(r"\bLABEL\s*\{([^}]*)\}\s*;", re.IGNORECASE | re.DOTALL)
_INPUTOFFS_RE = re.compile(r"\bINPUTOFFS\s+(?:\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE)
_CPU_RE = re.compile(r'\bCPU\s+"([^"]+)"\s*;', re.IGNORECASE)
_FIELD_RE = {
    "start_addr": re.compile(r"\bSTARTADDR\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
    "input_offs": re.compile(r"\bINPUTOFFS\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
    "input_size": re.compile(r"\bINPUTSIZE\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE),
}
_RANGE_START_RE = re.compile(r"\bSTART\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE)
_RANGE_END_RE = re.compile(r"\bEND\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE)
_RANGE_TYPE_RE = re.compile(r"\bTYPE\s+([A-Za-z_][A-Za-z0-9_]*)\s*;", re.IGNORECASE)
_LABEL_NAME_RE = re.compile(r'\bNAME\s+"([^"]+)"\s*;', re.IGNORECASE)
_LABEL_ADDR_RE = re.compile(r"\bADDR\s+(\$[0-9A-Fa-f]+|\d+)\s*;", re.IGNORECASE)
_EQUATE_RE = re.compile(r"^\s*([A-Za-z_][A-Za-z0-9_]*)\s*:?=\s*([^;]+?)(?:;(.*))?$")
_MID_INSN_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*)\s*:=\s*\*\s*\+\s*(\d+)\b")
_BYTE_LINE_RE = re.compile(
    r"^(?:[A-Za-z_][A-Za-z0-9_]*:\s*)?\.byte\s+.*;\s*([0-9A-Fa-f]{4})\b"
)

_INSN_LINE_RE = re.compile(
    r"^(?P<label>(?:\w+:)?)\s+[a-z]{3}\s*(?P<operand>\S*)\s*; (?P<addr>[0-9A-F]{4}) "
    r"[0-9A-F]{2}(?P<rest>(?: [0-9A-F]{2})*\s+)(?P<text>\S.*)$"
)


@dataclass(frozen=True)
class RangeSpec:
    start: int
    end: int
    kind: str


@dataclass(frozen=True)
class LabelSpec:
    name: str
    addr: int


@dataclass(frozen=True)
class Segment:
    name: str
    info_path: Path
    start_addr: int
    input_offs: int
    input_size: int
    asmincs: tuple[str, ...]
    ranges: tuple[RangeSpec, ...] = ()
    labels: tuple[LabelSpec, ...] = ()
    cpu: str = "6502"

    @property
    def end_addr(self) -> int:
        return self.start_addr + self.input_size - 1

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "info": self.info_path.name,
            "cpu": self.cpu,
            "start_addr": f"${self.start_addr:04x}",
            "input_offs": f"{self.input_offs:#x}",
            "input_size": f"{self.input_size:#x}",
            "asmincs": list(self.asmincs),
        }


def _parse_da65_int(token: str) -> int:
    text = token.strip()
    if text.startswith("$"):
        return int(text[1:], 16)
    return int(text, 10)


def _strip_info_comments(text: str) -> str:
    return "\n".join(line.split("#", 1)[0] for line in text.splitlines())


def validate_inc(path: Path) -> dict[int, str]:
    """Verify every equate line has a non-empty inline ';' comment.

    Pinned da65 (eebf54af) passes NULL to SetComment() when an ASMINC equate
    has no trailing comment, causing a crash. Returns {addr: name} for equates.
    """
    text = path.read_text(encoding="utf-8")
    equates: dict[int, str] = {}
    for lineno, raw in enumerate(text.splitlines(), 1):
        line = raw.strip()
        if not line or line.startswith(";"):
            continue
        match = _EQUATE_RE.match(raw)
        if not match:
            raise ValueError(f"{path.name}:{lineno}: unsupported ASMINC line")
        name, val_str, comment = match.group(1), match.group(2), match.group(3)
        if comment is None or not comment.strip():
            raise ValueError(
                f"{path.name}:{lineno}: missing inline ';' comment (da65 ASMINC crash)"
            )
        try:
            addr = _parse_da65_int(val_str)
        except ValueError:
            continue
        equates[addr] = name
    return equates


def _parse_ranges(text: str, info_name: str, lo: int, hi: int) -> tuple[RangeSpec, ...]:
    ranges: list[RangeSpec] = []
    for match in _RANGE_RE.finditer(text):
        body = match.group(1)
        m_start = _RANGE_START_RE.search(body)
        m_end = _RANGE_END_RE.search(body)
        m_type = _RANGE_TYPE_RE.search(body)
        if not (m_start and m_end and m_type):
            raise ValueError(f"{info_name}: RANGE requires START, END, and TYPE")
        start = _parse_da65_int(m_start.group(1))
        end = _parse_da65_int(m_end.group(1))
        kind = m_type.group(1)
        if start > end:
            raise ValueError(f"{info_name}: RANGE ${start:04x}-${end:04x} inverted")
        if start < lo or end > hi:
            raise ValueError(
                f"{info_name}: RANGE ${start:04x}-${end:04x} outside "
                f"segment ${lo:04x}-${hi:04x}"
            )
        ranges.append(RangeSpec(start=start, end=end, kind=kind))
    ordered = sorted(ranges, key=lambda r: (r.start, r.end))
    for prev, curr in itertools.pairwise(ordered):
        if curr.start <= prev.end:
            raise ValueError(
                f"{info_name}: overlapping RANGEs "
                f"${prev.start:04x}-${prev.end:04x} and "
                f"${curr.start:04x}-${curr.end:04x}"
            )
    return tuple(ordered)


def _parse_labels(
    text: str, info_name: str, lo: int, hi: int, ranges: tuple[RangeSpec, ...]
) -> tuple[LabelSpec, ...]:
    labels: list[LabelSpec] = []
    skip_ranges = [r for r in ranges if r.kind.lower() == "skip"]
    seen_addrs: dict[int, str] = {}
    for match in _LABEL_RE.finditer(text):
        body = match.group(1)
        m_name = _LABEL_NAME_RE.search(body)
        m_addr = _LABEL_ADDR_RE.search(body)
        if not (m_name and m_addr):
            raise ValueError(f"{info_name}: LABEL requires NAME and ADDR")
        name = m_name.group(1)
        addr = _parse_da65_int(m_addr.group(1))
        if addr < lo or addr > hi:
            raise ValueError(
                f"{info_name}: LABEL {name} (${addr:04x}) outside "
                f"segment ${lo:04x}-${hi:04x}"
            )
        if addr in seen_addrs:
            raise ValueError(
                f"{info_name}: duplicate LABEL address ${addr:04x} "
                f"({seen_addrs[addr]} and {name})"
            )
        for skip in skip_ranges:
            if skip.start <= addr <= skip.end:
                raise ValueError(
                    f"{info_name}: LABEL {name} (${addr:04x}) inside "
                    f"Skip range ${skip.start:04x}-${skip.end:04x}"
                )
        seen_addrs[addr] = name
        labels.append(LabelSpec(name=name, addr=addr))
    return tuple(labels)


def parse_segment(info_path: Path) -> Segment:
    """Parse and statically validate GLOBAL, ASMINC, RANGE, and LABEL blocks."""
    text = _strip_info_comments(info_path.read_text(encoding="utf-8"))
    glob = _GLOBAL_RE.search(text)
    if not glob:
        raise ValueError(f"{info_path.name}: missing GLOBAL block")
    body = glob.group(1)
    values: dict[str, int] = {}
    for key, pattern in _FIELD_RE.items():
        match = pattern.search(body)
        if not match:
            raise ValueError(f"{info_path.name}: missing {key.upper()} in GLOBAL")
        values[key] = _parse_da65_int(match.group(1))
    if values["input_size"] <= 0:
        raise ValueError(f"{info_path.name}: INPUTSIZE must be positive")
    if not 0 <= values["start_addr"] <= 0xFFFF:
        raise ValueError(f"{info_path.name}: STARTADDR out of 16-bit range")
    if values["start_addr"] + values["input_size"] > 0x10000:
        raise ValueError(f"{info_path.name}: segment overflows 6502 address space")
    lo = values["start_addr"]
    hi = lo + values["input_size"] - 1
    cpu = _CPU_RE.search(body)
    asmincs = tuple(_ASMINC_RE.findall(text))
    ranges = _parse_ranges(text, info_path.name, lo, hi)
    labels = _parse_labels(text, info_path.name, lo, hi, ranges)
    return Segment(
        name=info_path.stem,
        info_path=info_path,
        start_addr=lo,
        input_offs=values["input_offs"],
        input_size=values["input_size"],
        asmincs=asmincs,
        ranges=ranges,
        labels=labels,
        cpu=cpu.group(1) if cpu else "6502",
    )


def board_disasm_dir(board: str = boards.DEFAULT_BOARD) -> Path:
    profile = boards.get_board(board)
    return DISASM_DIR / profile.id


def list_segments(
    disasm_dir: Path | None = None, *, board: str = boards.DEFAULT_BOARD
) -> list[Segment]:
    if disasm_dir is not None:
        if not disasm_dir.is_dir():
            raise ValueError(f"disassembly map directory not found: {disasm_dir}")
        return [parse_segment(p) for p in sorted(disasm_dir.glob("*.info"))]
    dirs = [board_disasm_dir(board), VT369_DISASM_DIR]
    info_files: list[Path] = []
    for d in dirs:
        if d.is_dir():
            info_files.extend(d.glob("*.info"))
    if not info_files:
        raise ValueError(f"no disassembly maps found for board '{board}'")
    return [parse_segment(p) for p in sorted(info_files, key=lambda p: p.stem)]


def resolve_board(image_path: Path | None, board: str | None) -> str:
    if board is not None:
        return boards.get_board(board).id
    if image_path is not None and image_path.is_file():
        with fat.open_regular(image_path.resolve()) as stream:
            size = fat.regular_size(stream)
            if size != boards.ON_DIE_ROM_BYTES:
                sha1 = hashlib.sha1(fat.read_at(stream, 0, size)).hexdigest()
                detected = boards.detect_board(sha1)
                if detected is not None:
                    return detected.id
    return boards.DEFAULT_BOARD


def find_da65() -> Path:
    venv_bin = REPO_ROOT / ".venv" / "bin" / "da65"
    if venv_bin.is_file():
        return venv_bin
    found = shutil.which("da65")
    if found:
        return Path(found)
    raise ValueError(
        "da65 executable not found; run 'source ./activate' or install cc65"
    )


def _validate_image(
    image_path: Path,
    segments: list[Segment],
    *,
    board: str = boards.DEFAULT_BOARD,
    allow_unknown: bool,
    require_on_die_size: bool = True,
) -> Path:
    resolved = image_path.resolve()
    with fat.open_regular(resolved) as stream:
        size = fat.regular_size(stream)
        on_die = require_on_die_size and any(s.cpu == SPU_CPU for s in segments)
        if on_die and size != boards.ON_DIE_ROM_BYTES:
            raise ValueError("SPU segments need the 4 KiB on-die ROM dump")
        needed = max(s.input_offs + s.input_size for s in segments)
        if size < needed:
            raise ValueError(
                f"image too small ({size:#x} bytes); need at least {needed:#x}"
            )
        if not allow_unknown:
            data = fat.read_at(stream, 0, size)
            if on_die:
                known = boards.has_vt369_spu_rom(data)
            else:
                profile = boards.get_board(board)
                known = hashlib.sha1(data).hexdigest() == profile.flash_sha1
            if not known:
                kind = "on-die ROM" if on_die else f"{board} flash"
                raise ValueError(
                    f"unknown {kind} fingerprint; pass --allow-unknown to disassemble"
                )
    return resolved


def resolve_opcode_swap(
    image_path: Path | None,
    *,
    console: str | None = None,
    swap: str | None = None,
    cpu: str = "6502",
    registry_path: Path = consoles.DEFAULT_REGISTRY,
) -> str:
    """Resolve the CPU opcode swap mode from consoles.json or explicit flags."""
    if cpu == SPU_CPU:
        if swap is not None and swap != "none":
            raise ValueError("SPU code (vt3xx_spu) is never opcode-swapped")
        return "none"
    if swap is not None:
        if swap == "unknown":
            raise ValueError("specify a concrete opcode swap, not 'unknown'")
        consoles.swap_opcode(0, swap)
        return swap
    cid, reg_swap = consoles.lookup_opcode_swap(
        console_id=console, image_path=image_path, registry_path=registry_path
    )
    if reg_swap == "unknown":
        raise ValueError(
            f"console '{cid}' has unknown opcode_swap in consoles.json; pass --swap"
        )
    return reg_swap


def _unswap_code_opcodes(
    slice_data: bytes, segment: Segment, opcode_swap: str
) -> tuple[bytes, int]:
    """Unswap only CPU opcode bytes in Code ranges of a segment slice."""
    if opcode_swap == "none":
        return slice_data, 0
    out = bytearray(slice_data)
    changed = 0
    code = [(r.start, r.end) for r in segment.ranges if r.kind.lower() == "code"]
    if not segment.ranges:
        code = [(segment.start_addr, segment.end_addr)]
    for start, end in code:
        addr = start
        while addr <= end:
            pos = addr - segment.start_addr
            raw_op = out[pos]
            plain_op = consoles.swap_opcode(raw_op, opcode_swap)
            length = 1 + (plain_op in _TWO_BYTES) + 2 * (plain_op in _THREE_BYTES)
            if plain_op != raw_op and addr + length - 1 <= end:
                out[pos] = plain_op
                changed += 1
            addr += length
    return bytes(out), changed


def _swap_spu_opcodes(
    slice_data: bytes, segment: Segment
) -> tuple[bytes, dict[int, int]]:
    """Return a segment slice copy da65 can decode and original SPU opcodes."""
    out = bytearray(slice_data)
    swapped: dict[int, int] = {}
    code = [(r.start, r.end) for r in segment.ranges if r.kind.lower() == "code"]
    if not segment.ranges:
        code = [(segment.start_addr, segment.end_addr)]
    for start, end in code:
        addr = start
        while addr <= end:
            pos = addr - segment.start_addr
            opcode = out[pos]
            stand_in = _SPU_OPCODES.get(opcode, (opcode,))[0]
            length = 1 + (stand_in in _TWO_BYTES) + 2 * (stand_in in _THREE_BYTES)
            if stand_in != opcode and addr + length - 1 <= end:
                out[pos] = stand_in
                swapped[addr] = opcode
            addr += length
    return bytes(out), swapped


def _restore_spu_opcodes(listing: str, swapped: dict[int, int]) -> str:
    """Put the SPU opcodes back into a listing of the swapped copy."""
    lines = listing.splitlines()
    left = dict(swapped)
    for i, raw in enumerate(lines):
        match = _INSN_LINE_RE.match(raw)
        if not match or int(match["addr"], 16) not in left:
            continue
        opcode = left.pop(int(match["addr"], 16))
        # The macro name implies the addressing mode, so keep the address only.
        operand = re.sub(r"^a:|^\(|\),y$|,[xy]$", "", match["operand"])
        text = chr(opcode) if 0x20 < opcode < 0x7F else "."
        head = f"{match['label']:<8}{_SPU_OPCODES[opcode][1]} {operand}".rstrip()
        lines[i] = (
            f"{head:<48}; {match['addr']} {opcode:02X}{match['rest']}{text}"
            f"{match['text'][1:]}"
        )
    if left:
        first = min(left)
        raise ValueError(f"da65 did not decode the SPU opcode at ${first:04x}")
    return "\n".join(lines) + "\n"


def _run_da65(
    image_path: Path,
    segment: Segment,
    *,
    da65_bin: Path,
    cwd: Path,
    opcode_swap: str = "none",
) -> str:
    inc_equates: dict[int, tuple[str, str]] = {}
    for rel in segment.asmincs:
        inc_path = (cwd / rel).resolve()
        if not inc_path.is_file():
            raise ValueError(f"{segment.info_path.name}: missing ASMINC file {rel}")
        for addr, name in validate_inc(inc_path).items():
            inc_equates[addr] = (name, inc_path.name)
    for lbl in segment.labels:
        if lbl.addr in inc_equates:
            inc_name, inc_file = inc_equates[lbl.addr]
            raise ValueError(
                f"{segment.info_path.name}: LABEL {lbl.name} (${lbl.addr:04x}) "
                f"collides with {inc_name} in {inc_file}"
            )
    if segment.cpu == SPU_CPU:
        with fat.open_regular(image_path) as stream:
            raw_slice = fat.read_at(stream, segment.input_offs, segment.input_size)
        data, swapped = _swap_spu_opcodes(raw_slice, segment)
        info = _INPUTOFFS_RE.sub(
            "INPUTOFFS   $0;",
            _CPU_RE.sub('CPU "6502";', segment.info_path.read_text(encoding="utf-8")),
        )
        with tempfile.TemporaryDirectory() as td:
            tmp_info = Path(td) / segment.info_path.name
            tmp_info.write_text(info, encoding="utf-8")
            tmp_image = Path(td) / image_path.name
            tmp_image.write_bytes(data)
            listing = _call_da65(da65_bin, tmp_info, tmp_image, cwd)
            listing = listing.replace(str(tmp_image), str(image_path))
        return _restore_spu_opcodes(listing, swapped)
    if opcode_swap != "none":
        with fat.open_regular(image_path) as stream:
            raw_slice = fat.read_at(stream, segment.input_offs, segment.input_size)
        data, changed = _unswap_code_opcodes(raw_slice, segment, opcode_swap)
        info = _INPUTOFFS_RE.sub(
            "INPUTOFFS   $0;", segment.info_path.read_text(encoding="utf-8")
        )
        with tempfile.TemporaryDirectory() as td:
            tmp_info = Path(td) / segment.info_path.name
            tmp_info.write_text(info, encoding="utf-8")
            tmp_image = Path(td) / image_path.name
            tmp_image.write_bytes(data)
            listing = _call_da65(da65_bin, tmp_info, tmp_image, cwd)
            listing = listing.replace(str(tmp_image), str(image_path))
        note = f"; Opcode swap: {opcode_swap} ({changed} code opcodes unswapped)\n"
        return note + listing
    return _call_da65(da65_bin, segment.info_path.resolve(), image_path, cwd)


def _call_da65(da65_bin: Path, info: Path, image: Path, cwd: Path) -> str:
    cmd = [str(da65_bin), "-i", str(info), str(image)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit status {proc.returncode}"
        raise ValueError(f"da65 failed on {info.stem}: {detail}")
    return proc.stdout


def _in_code_range(addr: int, segment: Segment) -> bool:
    if not segment.ranges:
        return segment.start_addr <= addr <= segment.end_addr
    for rng in segment.ranges:
        if rng.start <= addr <= rng.end:
            return rng.kind.lower() == "code"
    return False


def lint_listing(listing: str, segment: Segment) -> dict:
    """Inspect a da65 listing for misaligned labels and unsplit inline data.

    Returns {"segment": name, "errors": [...], "warnings": [...]}.
    - errors: named .info LABEL emitted as 'name := * + N' (off-by-N or table).
    - warnings: auto 'Lxxxx := * + N' labels and '.byte' spans inside Code.
    """
    named_labels = {lbl.name: lbl.addr for lbl in segment.labels}
    errors: list[dict] = []
    warnings: list[dict] = []
    byte_hits: list[tuple[int, int]] = []

    for lineno, raw in enumerate(listing.splitlines(), 1):
        mid = _MID_INSN_RE.match(raw)
        if mid:
            sym = mid.group(1)
            offset = int(mid.group(2))
            if sym in named_labels:
                errors.append(
                    {
                        "kind": "named-mid-instruction",
                        "line": lineno,
                        "symbol": sym,
                        "addr": f"${named_labels[sym]:04x}",
                        "detail": f"{sym} := * + {offset}",
                    }
                )
            else:
                warnings.append(
                    {
                        "kind": "auto-mid-instruction",
                        "line": lineno,
                        "symbol": sym,
                        "detail": f"{sym} := * + {offset}",
                    }
                )
            continue
        bmatch = _BYTE_LINE_RE.match(raw.strip())
        if bmatch:
            addr = int(bmatch.group(1), 16)
            if _in_code_range(addr, segment):
                byte_hits.append((lineno, addr))

    # Group nearby illegal-opcode .byte hits inside Code ranges into spans.
    if byte_hits:
        span_start_line, span_start_addr = byte_hits[0]
        span_end_addr = span_start_addr
        count = 1
        for lineno, addr in byte_hits[1:]:
            if addr <= span_end_addr + 4:
                span_end_addr = addr
                count += 1
            else:
                warnings.append(
                    {
                        "kind": "code-illegal-byte",
                        "line": span_start_line,
                        "start": f"${span_start_addr:04x}",
                        "end": f"${span_end_addr:04x}",
                        "count": count,
                    }
                )
                span_start_line, span_start_addr = lineno, addr
                span_end_addr = addr
                count = 1
        warnings.append(
            {
                "kind": "code-illegal-byte",
                "line": span_start_line,
                "start": f"${span_start_addr:04x}",
                "end": f"${span_end_addr:04x}",
                "count": count,
            }
        )

    return {"segment": segment.name, "errors": errors, "warnings": warnings}


def _select_segments(
    segment_names: list[str] | None,
    disasm_dir: Path | None,
    image_path: Path,
    *,
    board: str = boards.DEFAULT_BOARD,
) -> list[Segment]:
    """Return the named segments, or all segments that belong to the image."""
    all_segments = {s.name: s for s in list_segments(disasm_dir, board=board)}
    if segment_names is None:
        on_die = image_path.stat().st_size == boards.ON_DIE_ROM_BYTES
        selected = [
            all_segments[name]
            for name in sorted(all_segments)
            if (all_segments[name].cpu == SPU_CPU) == on_die
        ]
    else:
        selected = []
        for name in segment_names:
            if name not in all_segments:
                known = ", ".join(sorted(all_segments))
                raise ValueError(f"unknown segment '{name}'; known: {known}")
            selected.append(all_segments[name])
    if not selected:
        raise ValueError("no segments selected")
    return selected


def render(
    image_path: Path,
    segment_name: str,
    *,
    disasm_dir: Path | None = None,
    board: str | None = None,
    console: str | None = None,
    swap: str | None = None,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    allow_unknown: bool = False,
) -> str:
    resolved_board = resolve_board(image_path, board)
    seg = _select_segments(
        [segment_name], disasm_dir, image_path, board=resolved_board
    )[0]
    resolved = _validate_image(
        image_path, [seg], board=resolved_board, allow_unknown=allow_unknown
    )
    eff_swap = resolve_opcode_swap(resolved, console=console, swap=swap, cpu=seg.cpu)
    exe = da65_bin if da65_bin is not None else find_da65()
    return _run_da65(resolved, seg, da65_bin=exe, cwd=cwd, opcode_swap=eff_swap)


DEFAULT_HW_ASMINCS: tuple[str, ...] = (
    "src/inc/regs/ppu.inc",
    "src/inc/regs/apu.inc",
    "src/inc/regs/vt_ppu.inc",
    "src/inc/regs/vt_sys.inc",
    "src/inc/regs/vt_gpio.inc",
    "src/inc/regs/vt_storage.inc",
)
DEFAULT_SPU_ASMINCS: tuple[str, ...] = ("src/inc/regs/spu.inc",)


def render_range(
    image_path: Path,
    *,
    offset: int,
    size: int,
    start_addr: int,
    board: str | None = None,
    console: str | None = None,
    swap: str | None = None,
    cpu: str = "6502",
    asmincs: tuple[str, ...] | None = None,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    allow_unknown: bool = False,
) -> str:
    """Disassemble an arbitrary unmapped byte range using a temporary da65 map."""
    if offset < 0:
        raise ValueError("offset must be non-negative")
    if size <= 0:
        raise ValueError("size must be positive")
    if not 0 <= start_addr <= 0xFFFF or start_addr + size > 0x10000:
        raise ValueError("range overflows 6502 16-bit address space")
    if cpu not in ("6502", SPU_CPU):
        raise ValueError(f"unsupported cpu {cpu!r}; expected '6502' or '{SPU_CPU}'")
    resolved_board = resolve_board(image_path, board)
    eff_asmincs = (
        asmincs
        if asmincs is not None
        else (DEFAULT_SPU_ASMINCS if cpu == SPU_CPU else DEFAULT_HW_ASMINCS)
    )
    end_addr = start_addr + size - 1
    lines = [
        "GLOBAL {",
        f'    CPU         "{cpu}";',
        f"    STARTADDR   ${start_addr:04X};",
        f"    INPUTOFFS   ${offset:X};",
        f"    INPUTSIZE   ${size:X};",
        "    COMMENTS    4;",
        "};",
    ]
    for inc in eff_asmincs:
        lines.append(f'ASMINC {{ FILE "{inc}"; }};')
    if cpu != SPU_CPU and end_addr == 0xFFFF and size >= 6:
        if start_addr < 0xFFFA:
            lines.append(f"RANGE {{ START ${start_addr:04X}; END $FFF9; TYPE Code; }};")
        lines.append("RANGE { START $FFFA; END $FFFF; TYPE AddrTable; };")
    else:
        lines.append(
            f"RANGE {{ START ${start_addr:04X}; END ${end_addr:04X}; TYPE Code; }};"
        )
    with tempfile.TemporaryDirectory() as td:
        tmp_info = Path(td) / f"range_{offset:x}.info"
        tmp_info.write_text("\n".join(lines) + "\n", encoding="utf-8")
        seg = parse_segment(tmp_info)
        resolved = _validate_image(
            image_path,
            [seg],
            board=resolved_board,
            allow_unknown=allow_unknown,
            require_on_die_size=False,
        )
        eff_swap = resolve_opcode_swap(resolved, console=console, swap=swap, cpu=cpu)
        exe = da65_bin if da65_bin is not None else find_da65()
        return _run_da65(resolved, seg, da65_bin=exe, cwd=cwd, opcode_swap=eff_swap)


def lint_segments(
    image_path: Path,
    segment_names: list[str] | None,
    *,
    disasm_dir: Path | None = None,
    board: str | None = None,
    console: str | None = None,
    swap: str | None = None,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    allow_unknown: bool = False,
) -> list[dict]:
    resolved_board = resolve_board(image_path, board)
    selected = _select_segments(
        segment_names, disasm_dir, image_path, board=resolved_board
    )
    resolved = _validate_image(
        image_path, selected, board=resolved_board, allow_unknown=allow_unknown
    )
    exe = da65_bin if da65_bin is not None else find_da65()
    reports: list[dict] = []
    for seg in selected:
        eff_swap = resolve_opcode_swap(
            resolved, console=console, swap=swap, cpu=seg.cpu
        )
        listing = _run_da65(resolved, seg, da65_bin=exe, cwd=cwd, opcode_swap=eff_swap)
        reports.append(lint_listing(listing, seg))
    return reports


def write_listings(
    image_path: Path,
    segment_names: list[str] | None,
    output_dir: Path,
    *,
    disasm_dir: Path | None = None,
    board: str | None = None,
    console: str | None = None,
    swap: str | None = None,
    da65_bin: Path | None = None,
    cwd: Path = REPO_ROOT,
    force: bool = False,
    allow_unknown: bool = False,
    lint: bool = False,
) -> list[dict]:
    resolved_board = resolve_board(image_path, board)
    selected = _select_segments(
        segment_names, disasm_dir, image_path, board=resolved_board
    )
    resolved = _validate_image(
        image_path, selected, board=resolved_board, allow_unknown=allow_unknown
    )
    exe = da65_bin if da65_bin is not None else find_da65()

    targets = [(seg, output_dir / f"{seg.name}.s") for seg in selected]
    if not force:
        for _, dst in targets:
            if dst.exists():
                raise ValueError(f"output already exists: {dst} (use --force)")

    output_dir.mkdir(parents=True, exist_ok=True)
    written: list[dict] = []
    for seg, dst in targets:
        eff_swap = resolve_opcode_swap(
            resolved, console=console, swap=swap, cpu=seg.cpu
        )
        listing = _run_da65(resolved, seg, da65_bin=exe, cwd=cwd, opcode_swap=eff_swap)
        dst.write_text(listing, encoding="utf-8")
        entry: dict = {
            "segment": seg.name,
            "output": str(dst),
            "bytes": len(listing.encode("utf-8")),
        }
        if lint:
            report = lint_listing(listing, seg)
            entry["errors"] = report["errors"]
            entry["warnings"] = report["warnings"]
        written.append(entry)
    return written
