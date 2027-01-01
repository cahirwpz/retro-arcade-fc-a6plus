"""Interpret straight-line code in ROM dumps as hardware register accesses.

consoles.py builds its masks, tuples, sequence and unlisted views on these blocks.
A block starts at an absolute I/O access and ends at the first branch, return or
unknown opcode. A single image may mix opcode encodings, so callers can scan several.
Instruction decoding lives in opcodes.py.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

from vt369lib.opcodes import Instruction, decoder, encodings

MAX_STEPS = 256
LOGIC = {"and": "&", "ora": "|", "eor": "^", "cmp": "cmp "}
ENDS = frozenset({"brk", "jmp", "rti", "rts"})
STORES = ("sta", "stx", "sty")
LOADS = ("lda", "ldx", "ldy")
KEEPS_FLAGS = frozenset({*STORES, "nop", "pha", "php", "txs"})

Decode = Callable[[bytes, int], Instruction | None]


@dataclass(frozen=True)
class Access:
    offset: int
    addr: int
    kind: str  # "W" write, "R" read, "M" read-modify-write, "P" polled bit test
    value: int | None = None
    ops: str = ""

    def text(self) -> str:
        """Render what happened to the register, without its address."""
        if self.kind in "MP":
            return self.ops
        if self.kind == "R":
            return "read"
        return "dyn" if self.value is None else f"${self.value:02X}"


@dataclass(frozen=True)
class Block:
    offset: int
    end: int
    encoding: str
    accesses: tuple[Access, ...]

    def addrs(self) -> set[int]:
        return {a.addr for a in self.accesses}


@dataclass
class _State:
    """Known register immediates, and the I/O read that A or the flags came from."""

    known: dict[str, int | None] = field(default_factory=dict)
    source: int | None = None  # index of the read that A came from
    tested: int | None = None  # index of the read that BIT tested
    ops: list[str] = field(default_factory=list)

    def drop_read(self) -> None:
        self.source, self.tested, self.ops = None, None, []


def _poll(state: _State, insn: Instruction, out: list[Access]) -> None:
    """Turn the read behind a conditional branch into a polled bit test."""
    idx = state.source if state.tested is None else state.tested
    ops = state.ops if state.tested is None else ["bit"]
    if idx is None or not (ops or insn.mnemonic in ("bmi", "bpl")):
        return
    target = insn.end + (insn.operand ^ 0x80) - 0x80
    loop = " loop" if target == out[idx].offset else ""
    text = " ".join([*ops, insn.mnemonic]) + loop
    out[idx] = Access(out[idx].offset, out[idx].addr, "P", ops=text)


def _store(state: _State, insn: Instruction, out: list[Access]) -> None:
    src = state.source if insn.mnemonic == "sta" and state.ops else None
    if src is not None and insn.mode == "abs" and out[src].addr == insn.operand:
        text = " ".join(state.ops)
        out[src] = Access(out[src].offset, insn.operand, "M", ops=text)
        state.drop_read()
        return
    value = state.known.get(insn.mnemonic[2]) if insn.mode == "abs" else None
    out.append(Access(insn.offset, insn.operand, "W", value))


def _preload(data: bytes, first: Instruction, decode: Decode) -> _State:
    """Recover the immediate loaded right before the block's first store."""
    state = _State()
    prev = decode(data, first.offset - 2) if first.offset >= 2 else None
    if prev and prev.mnemonic in LOADS and prev.mode == "imm":
        state.known[prev.sets] = prev.operand
    return state


def _walk(
    data: bytes, first: Instruction, is_io: Callable[[int], bool], decode: Decode
) -> tuple[int, list[Access]]:
    state = _preload(data, first, decode)
    out: list[Access] = []
    insn: Instruction | None = first
    pos = first.offset
    for _ in range(MAX_STEPS):
        if insn is None or insn.mnemonic in ENDS:
            break
        pos = insn.end
        if insn.mode == "rel":
            _poll(state, insn, out)
            break
        io = insn.mode in ("abs", "abx", "aby") and is_io(insn.operand)
        if insn.mnemonic == "jsr":
            state = _State()
        elif insn.mnemonic in STORES:
            if io:
                _store(state, insn, out)
        elif insn.mnemonic == "bit":
            state.drop_read()
            if io:
                state.tested = len(out)
                out.append(Access(insn.offset, insn.operand, "R"))
        elif insn.mnemonic in LOGIC and insn.mode == "imm":
            if state.source is not None:
                state.ops.append(f"{LOGIC[insn.mnemonic]}{insn.operand:02X}")
            if insn.sets:
                state.known["a"] = None
        elif insn.mnemonic not in KEEPS_FLAGS:
            state.drop_read()
            if insn.sets:
                state.known[insn.sets] = None
            if insn.mnemonic in LOADS and insn.mode == "imm":
                state.known[insn.sets] = insn.operand
            elif insn.mnemonic in LOADS and insn.mode == "abs" and io:
                if insn.mnemonic == "lda":
                    state.source = len(out)
                out.append(Access(insn.offset, insn.operand, "R"))
        insn = decode(data, pos)
    return pos, out


def _drop_overlaps(blocks: list[Block]) -> list[Block]:
    """Where encodings decode the same bytes, keep the block with more accesses."""
    taken: list[Block] = []
    used: set[int] = set()
    for block in sorted(blocks, key=lambda b: (-len(b.accesses), b.offset)):
        cells = {a.offset for a in block.accesses}
        if cells.isdisjoint(used):
            used |= cells
            taken.append(block)
    return sorted(taken, key=lambda b: b.offset)


def scan_blocks(
    data: bytes,
    ranges: Iterable[tuple[int, int]],
    *,
    swaps: Iterable[str] = ("none",),
    spu: bool = False,
    min_distinct: int = 2,
) -> list[Block]:
    """Find straight-line blocks touching min_distinct registers inside ranges."""
    spans = tuple(ranges)

    def is_io(addr: int) -> bool:
        return any(lo <= addr <= hi for lo, hi in spans)

    pages = {page for lo, hi in spans for page in range(lo >> 8, (hi >> 8) + 1)}
    found: list[Block] = []
    for swap in dict.fromkeys(swaps):
        decode = decoder(swap, spu=spu)
        ops = {
            code
            for name in (*STORES, *LOADS, "bit")
            for mode, code in encodings(name, swap).items()
            if mode == "abs" or (name == "sta" and mode in ("abx", "aby"))
        }
        op_cls, page_cls = (
            re.escape(bytes(sorted(ops))),
            re.escape(bytes(sorted(pages))),
        )
        pat = re.compile(b"[" + op_cls + b"].[" + page_cls + b"]", re.S)
        pos = 0
        while (m := pat.search(data, pos)) is not None:
            pos = m.start() + 1
            first = decode(data, m.start())
            if first is None or not is_io(first.operand):
                continue
            end, accesses = _walk(data, first, is_io, decode)
            if len({a.addr for a in accesses}) >= min_distinct:
                found.append(Block(m.start(), end, swap, tuple(accesses)))
                pos = end
    return _drop_overlaps(found)
