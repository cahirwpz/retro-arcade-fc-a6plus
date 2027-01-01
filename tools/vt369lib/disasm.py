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
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from pathlib import Path

from vt369lib import boards, fat, opcodes, paths, registry

DISASM_DIR = paths.REPO_ROOT / paths.DISASM
VT369_DISASM_DIR = DISASM_DIR / "vt369"

SPU_CPU = "vt3xx_spu"
# Main-CPU code in plain opcodes, whatever the board's opcode_swap says.
PLAIN_CPU = "6502_plain"
DEFAULT_ASMINCS = {
    "6502": f"{paths.INC}/regs/cpu_all.inc",
    SPU_CPU: f"{paths.INC}/regs/spu.inc",
}

_TOKEN_RE = re.compile(
    r"""(?P<skip>[^\S\n]+|\#[^\n]*) | (?P<newline>\n) | (?P<string>"[^"\n]*")
    | (?P<number>\$[0-9A-Fa-f]+|\d+) | (?P<word>[A-Za-z_]\w*) | (?P<punct>.)""",
    re.VERBOSE,
)
_INPUTOFFS_RE = re.compile(r"\bINPUTOFFS\s+[^\s;]+\s*;", re.IGNORECASE)
_CPU_RE = re.compile(r'\bCPU\s+"[^"]+"\s*;', re.IGNORECASE)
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
    info_name: str
    info_text: str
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

    @property
    def code_ranges(self) -> list[tuple[int, int]]:
        if not self.ranges:
            return [(self.start_addr, self.end_addr)]
        return [(r.start, r.end) for r in self.ranges if r.kind == "code"]

    def to_dict(self) -> dict:
        return {
            "name": self.name,
            "info": self.info_name,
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


@dataclass(frozen=True)
class Block:
    name: str
    line: int
    fields: dict[str, str | int]


def _tokenize(text: str) -> Iterator[tuple[str, str, int]]:
    """Yield (kind, text, line); the kind of punctuation is the character itself."""
    line = 1
    for match in _TOKEN_RE.finditer(text):
        kind, token = match.lastgroup, match.group()
        if kind == "newline":
            line += 1
        elif kind != "skip":
            yield token if kind == "punct" else kind, token, line
    yield "end of file", "end of file", line


def _parse_blocks(text: str, info: str) -> list[Block]:
    """Parse .info text by its grammar, naming the line of any syntax error.

    file  := block* ;  block := word "{" field* "}" ";"
    field := word (string | number | word) ";"
    """
    tokens = _tokenize(text)

    def take(*kinds: str) -> tuple[str, str, int]:
        kind, token, line = next(tokens)
        if kind not in kinds:
            expected = " or ".join(kinds)
            raise ValueError(f"{info}:{line}: expected {expected}, got {token!r}")
        return kind, token, line

    blocks = []
    while (head := take("word", "end of file"))[0] == "word":
        take("{")
        fields: dict[str, str | int] = {}
        while (key := take("word", "}"))[0] == "word":
            kind, token, _ = take("string", "number", "word")
            fields[key[1].upper()] = (
                _parse_da65_int(token) if kind == "number" else token.strip('"')
            )
            take(";")
        take(";")
        blocks.append(Block(head[1].upper(), head[2], fields))
    return blocks


def _require(info: str, block: Block, **types: type) -> list:
    """Return the named fields in order, refusing missing or mistyped ones."""
    where = f"{info}:{block.line}: {block.name}"
    for name, kind in types.items():
        if name not in block.fields:
            raise ValueError(f"{where} requires {name}")
        if not isinstance(block.fields[name], kind):
            expected = "a number" if kind is int else "text"
            raise ValueError(f"{where} {name} must be {expected}")
    return [block.fields[name] for name in types]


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


def _check_ranges(ranges: list[RangeSpec], info: str, lo: int, hi: int) -> None:
    for r in ranges:
        if not lo <= r.start <= r.end <= hi:
            raise ValueError(
                f"{info}: RANGE ${r.start:04x}-${r.end:04x} inverted or outside "
                f"segment ${lo:04x}-${hi:04x}"
            )
    for prev, curr in itertools.pairwise(ranges):
        if curr.start <= prev.end:
            raise ValueError(
                f"{info}: overlapping RANGEs ${prev.start:04x}-${prev.end:04x} "
                f"and ${curr.start:04x}-${curr.end:04x}"
            )


def _check_labels(
    labels: list[LabelSpec], ranges: list[RangeSpec], info: str, lo: int, hi: int
) -> None:
    seen: dict[int, str] = {}
    for label in labels:
        where = f"{info}: LABEL {label.name} (${label.addr:04x})"
        if not lo <= label.addr <= hi:
            raise ValueError(f"{where} outside segment ${lo:04x}-${hi:04x}")
        if label.addr in seen:
            raise ValueError(f"{where} duplicates the address of {seen[label.addr]}")
        if any(r.kind == "skip" and r.start <= label.addr <= r.end for r in ranges):
            raise ValueError(f"{where} inside a Skip range")
        seen[label.addr] = label.name


def parse_segment(info_path: Path) -> Segment:
    return parse_info(info_path.name, info_path.read_text(encoding="utf-8"))


def parse_info(info: str, text: str) -> Segment:
    """Parse and statically validate GLOBAL, ASMINC, RANGE, and LABEL blocks."""
    blocks = _parse_blocks(text, info)
    glob = next((block for block in blocks if block.name == "GLOBAL"), None)
    if glob is None:
        raise ValueError(f"{info}: missing GLOBAL block")
    glob.fields.setdefault("CPU", "6502")
    lo, offs, size, cpu = _require(
        info, glob, STARTADDR=int, INPUTOFFS=int, INPUTSIZE=int, CPU=str
    )
    if size <= 0 or lo < 0 or lo + size > 0x10000:
        raise ValueError(f"{info}: segment outside the 6502 address space")
    hi = lo + size - 1
    ranges, labels, asmincs = [], [], []
    for block in blocks:
        if block.name == "RANGE":
            start, end, kind = _require(info, block, START=int, END=int, TYPE=str)
            ranges.append(RangeSpec(start, end, kind.lower()))
        elif block.name == "LABEL":
            labels.append(LabelSpec(*_require(info, block, NAME=str, ADDR=int)))
        elif block.name == "ASMINC":
            asmincs += _require(info, block, FILE=str)
    ranges.sort(key=lambda r: (r.start, r.end))
    _check_ranges(ranges, info, lo, hi)
    _check_labels(labels, ranges, info, lo, hi)
    return Segment(
        name=Path(info).stem,
        info_name=info,
        info_text=text,
        start_addr=lo,
        input_offs=offs,
        input_size=size,
        asmincs=tuple(asmincs),
        ranges=tuple(ranges),
        labels=tuple(labels),
        cpu=cpu,
    )


def label_offsets(board: str, *names: str) -> tuple[int, ...]:
    """File offsets of the named labels in the maps of a board; skip unknown names."""
    directory = board_disasm_dir(board)
    return tuple(
        seg.input_offs + label.addr - seg.start_addr
        for seg in list_segments(directory)
        for label in seg.labels
        if label.name in names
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


def find_da65() -> Path:
    venv_bin = paths.REPO_ROOT / ".venv" / "bin" / "da65"
    if venv_bin.is_file():
        return venv_bin
    found = shutil.which("da65")
    if found:
        return Path(found)
    raise ValueError(
        "da65 executable not found; run 'source ./activate' or install cc65"
    )


def resolve_opcode_swap(
    image_path: Path | None,
    *,
    console: str | None = None,
    swap: str | None = None,
    cpu: str = "6502",
    registry_path: Path = registry.DEFAULT_REGISTRY,
) -> str:
    """Resolve the CPU opcode swap mode from consoles.json or explicit flags."""
    if cpu == SPU_CPU:
        if swap is not None and swap != "none":
            raise ValueError("SPU code (vt3xx_spu) is never opcode-swapped")
        return "none"
    if cpu == PLAIN_CPU and swap is None:
        return "none"
    if swap is not None:
        if swap == "unknown":
            raise ValueError("specify a concrete opcode swap, not 'unknown'")
        opcodes.swap_opcode(0, swap)
        return swap
    cid, reg_swap = registry.lookup_opcode_swap(
        console_id=console, image_path=image_path, registry_path=registry_path
    )
    if reg_swap == "unknown":
        raise ValueError(
            f"console '{cid}' has unknown opcode_swap in consoles.json; pass --swap"
        )
    return reg_swap


def _map_opcodes(
    data: bytes, segment: Segment, decode: Callable[[int], int]
) -> tuple[bytes, dict[int, int]]:
    """Map opcode bytes in Code ranges; return the copy and {addr: original}."""
    out = bytearray(data)
    changed: dict[int, int] = {}
    for addr, end in segment.code_ranges:
        while addr <= end:
            pos = addr - segment.start_addr
            raw, plain = out[pos], decode(out[pos])
            size = opcodes.length(plain)
            if plain != raw and addr + size - 1 <= end:
                out[pos] = plain
                changed[addr] = raw
            addr += size
    return bytes(out), changed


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
        head = (
            f"{match['label']:<8}{opcodes.spu_opcodes()[opcode][1]} {operand}".rstrip()
        )
        lines[i] = (
            f"{head:<48}; {match['addr']} {opcode:02X}{match['rest']}{text}"
            f"{match['text'][1:]}"
        )
    if left:
        first = min(left)
        raise ValueError(f"da65 did not decode the SPU opcode at ${first:04x}")
    return "\n".join(lines) + "\n"


def _check_asmincs(segment: Segment, cwd: Path) -> None:
    labels = {lbl.addr: lbl.name for lbl in segment.labels}
    for rel in segment.asmincs:
        inc_path = cwd / rel
        if not inc_path.is_file():
            raise ValueError(f"{segment.info_name}: missing ASMINC file {rel}")
        for addr, name in validate_inc(inc_path).items():
            if addr in labels:
                raise ValueError(
                    f"{segment.info_name}: LABEL {labels[addr]} (${addr:04x}) "
                    f"collides with {name} in {inc_path.name}"
                )


def _call_da65(da65_bin: Path, info: Path, image: Path, cwd: Path) -> str:
    cmd = [str(da65_bin), "-i", str(info), str(image)]
    proc = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, check=False)
    if proc.returncode != 0:
        detail = proc.stderr.strip() or f"exit status {proc.returncode}"
        raise ValueError(f"da65 failed on {info.stem}: {detail}")
    return proc.stdout


def lint_listing(listing: str, segment: Segment) -> dict:
    """Inspect a da65 listing for misaligned labels and unsplit inline data.

    Returns {"segment": name, "errors": [...], "warnings": [...]}.
    - errors: named .info LABEL emitted as 'name := * + N' (off-by-N or table).
    - warnings: auto 'Lxxxx := * + N' labels and '.byte' spans inside Code.
    """
    named = {lbl.name: lbl.addr for lbl in segment.labels}
    errors: list[dict] = []
    warnings: list[dict] = []
    spans: list[list[int]] = []  # [first line, first addr, last addr, count]
    for lineno, raw in enumerate(listing.splitlines(), 1):
        if mid := _MID_INSN_RE.match(raw):
            sym, offset = mid.groups()
            hit = {"line": lineno, "symbol": sym, "detail": f"{sym} := * + {offset}"}
            if sym in named:
                addr = f"${named[sym]:04x}"
                errors.append({"kind": "named-mid-instruction", **hit, "addr": addr})
            else:
                warnings.append({"kind": "auto-mid-instruction", **hit})
        elif byte := _BYTE_LINE_RE.match(raw.strip()):
            addr = int(byte.group(1), 16)
            if not any(lo <= addr <= hi for lo, hi in segment.code_ranges):
                continue
            if spans and addr <= spans[-1][2] + 4:
                spans[-1][2] = addr
                spans[-1][3] += 1
            else:
                spans.append([lineno, addr, addr, 1])
    warnings += [
        {
            "kind": "code-illegal-byte",
            "line": line,
            "start": f"${start:04x}",
            "end": f"${end:04x}",
            "count": count,
        }
        for line, start, end, count in spans
    ]
    return {"segment": segment.name, "errors": errors, "warnings": warnings}


def range_segment(offset: int, size: int, start_addr: int, cpu: str) -> Segment:
    """Describe an unmapped byte range as one Code segment plus 6502 vectors."""
    if offset < 0:
        raise ValueError("offset must be non-negative")
    if size <= 0:
        raise ValueError("size must be positive")
    if not 0 <= start_addr <= 0xFFFF or start_addr + size > 0x10000:
        raise ValueError("range overflows 6502 16-bit address space")
    if cpu not in DEFAULT_ASMINCS:
        raise ValueError(f"unsupported cpu {cpu!r}; use {sorted(DEFAULT_ASMINCS)}")
    end = start_addr + size - 1
    vectors = cpu != SPU_CPU and end == 0xFFFF and size >= 6
    code_end = 0xFFF9 if vectors else end
    ranges = []
    if start_addr <= code_end:
        ranges.append(f"START ${start_addr:04X}; END ${code_end:04X}; TYPE Code;")
    if vectors:
        ranges.append("START $FFFA; END $FFFF; TYPE AddrTable;")
    text = (
        f'GLOBAL {{ CPU "{cpu}"; STARTADDR ${start_addr:04X}; '
        f"INPUTOFFS ${offset:X}; INPUTSIZE ${size:X}; COMMENTS 4; }};\n"
        f'ASMINC {{ FILE "{DEFAULT_ASMINCS[cpu]}"; }};\n'
        + "".join(f"RANGE {{ {r} }};\n" for r in ranges)
    )
    return parse_info(f"range_{offset:x}.info", text)


class Disassembler:
    """One input image with its board, opcode swap and fingerprint policy."""

    def __init__(
        self,
        image: Path,
        *,
        board: str | None = None,
        console: str | None = None,
        swap: str | None = None,
        allow_unknown: bool = False,
        disasm_dir: Path | None = None,
        cwd: Path = paths.REPO_ROOT,
    ) -> None:
        self.image = image.resolve()
        self.data = fat.read_regular(self.image)
        self.on_die = len(self.data) == boards.ON_DIE_ROM_BYTES
        self.sha1 = hashlib.sha1(self.data).hexdigest()
        detected = boards.detect_board(self.sha1)
        default = detected.id if detected else boards.DEFAULT_BOARD
        self.board = boards.get_board(board or default)
        self.console, self.swap = console, swap
        self.allow_unknown = allow_unknown
        self.disasm_dir, self.cwd = disasm_dir, cwd

    def select(self, names: list[str] | None = None) -> list[Segment]:
        """Return the named segments, or all segments that belong to the image."""
        known = {s.name: s for s in list_segments(self.disasm_dir, board=self.board.id)}
        if names is None:
            names = [
                n for n in sorted(known) if (known[n].cpu == SPU_CPU) == self.on_die
            ]
        for name in names:
            if name not in known:
                raise ValueError(
                    f"unknown segment '{name}'; known: {', '.join(sorted(known))}"
                )
            if known[name].cpu == SPU_CPU and not self.on_die:
                raise ValueError("SPU segments need the 4 KiB on-die ROM dump")
        if not names:
            raise ValueError("no segments selected")
        segments = [known[n] for n in names]
        for segment in segments:  # refuse before any listing is written
            self._check_image(segment)
        return segments

    def _check_image(self, segment: Segment) -> None:
        end = segment.input_offs + segment.input_size
        if len(self.data) < end:
            raise ValueError(
                f"image too small ({len(self.data):#x} bytes); need at least {end:#x}"
            )
        if self.allow_unknown or self.sha1 == self.board.flash_sha1:
            return
        # has_vt369_spu_rom() vouches for the shared SPU half only.
        if end <= boards.SPU_ROM_BYTES and boards.has_vt369_spu_rom(self.data):
            return
        kind = "on-die ROM" if self.on_die else f"{self.board.id} flash"
        raise ValueError(
            f"unknown {kind} fingerprint; pass --allow-unknown to disassemble"
        )

    def listing(self, segment: Segment) -> str:
        """Render one segment through da65 on a temporary plain-6502 copy."""
        self._check_image(segment)
        _check_asmincs(segment, self.cwd)
        spu = segment.cpu == SPU_CPU
        swap = resolve_opcode_swap(
            self.image, console=self.console, swap=self.swap, cpu=segment.cpu
        )
        start = segment.input_offs
        data, changed = _map_opcodes(
            self.data[start : start + segment.input_size],
            segment,
            (lambda op: opcodes.spu_opcodes().get(op, (op,))[0])
            if spu
            else (lambda op: opcodes.swap_opcode(op, swap)),
        )
        info = _INPUTOFFS_RE.sub("INPUTOFFS $0;", segment.info_text)
        with tempfile.TemporaryDirectory() as td:
            tmp_info = Path(td) / segment.info_name
            tmp_info.write_text(_CPU_RE.sub('CPU "6502";', info), encoding="utf-8")
            tmp_image = Path(td) / self.image.name
            tmp_image.write_bytes(data)
            text = _call_da65(find_da65(), tmp_info, tmp_image, self.cwd)
            text = text.replace(str(tmp_image), str(self.image))
        if spu:
            return _restore_spu_opcodes(text, changed)
        if swap == "none":
            return text
        return f"; Opcode swap: {swap} ({len(changed)} code opcodes unswapped)\n{text}"
