"""6502 and VT3xx SPU instruction decoding, and VT-family opcode bit swaps."""

from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass

from vt369lib import spuisa

SWAPS: dict[str, tuple[tuple[int, int], ...]] = {
    "none": (),
    "d5_d6": ((5, 6),),
    "d1_d4": ((1, 4),),
    "d4_d5": ((4, 5),),
    "d6_d7": ((6, 7),),
    "d6_d7_d1_d2": ((6, 7), (1, 2)),
    "d4_d5_d1_d2": ((4, 5), (1, 2)),
}

# Operand bytes per addressing mode.
MODES = {
    **dict.fromkeys(("imp", "acc"), 0),
    **dict.fromkeys(("imm", "zp", "zpx", "zpy", "izx", "izy", "rel"), 1),
    **dict.fromkeys(("abs", "abx", "aby", "ind"), 2),
}
# The 151 documented opcodes: mnemonic, then mode:opcode pairs.
_DOCUMENTED = """
adc imm:69 zp:65 zpx:75 abs:6d abx:7d aby:79 izx:61 izy:71
and imm:29 zp:25 zpx:35 abs:2d abx:3d aby:39 izx:21 izy:31
asl acc:0a zp:06 zpx:16 abs:0e abx:1e
bcc rel:90
bcs rel:b0
beq rel:f0
bit zp:24 abs:2c
bmi rel:30
bne rel:d0
bpl rel:10
brk imp:00
bvc rel:50
bvs rel:70
clc imp:18
cld imp:d8
cli imp:58
clv imp:b8
cmp imm:c9 zp:c5 zpx:d5 abs:cd abx:dd aby:d9 izx:c1 izy:d1
cpx imm:e0 zp:e4 abs:ec
cpy imm:c0 zp:c4 abs:cc
dec zp:c6 zpx:d6 abs:ce abx:de
dex imp:ca
dey imp:88
eor imm:49 zp:45 zpx:55 abs:4d abx:5d aby:59 izx:41 izy:51
inc zp:e6 zpx:f6 abs:ee abx:fe
inx imp:e8
iny imp:c8
jmp abs:4c ind:6c
jsr abs:20
lda imm:a9 zp:a5 zpx:b5 abs:ad abx:bd aby:b9 izx:a1 izy:b1
ldx imm:a2 zp:a6 zpy:b6 abs:ae aby:be
ldy imm:a0 zp:a4 zpx:b4 abs:ac abx:bc
lsr acc:4a zp:46 zpx:56 abs:4e abx:5e
nop imp:ea
ora imm:09 zp:05 zpx:15 abs:0d abx:1d aby:19 izx:01 izy:11
pha imp:48
php imp:08
pla imp:68
plp imp:28
rol acc:2a zp:26 zpx:36 abs:2e abx:3e
ror acc:6a zp:66 zpx:76 abs:6e abx:7e
rti imp:40
rts imp:60
sbc imm:e9 zp:e5 zpx:f5 abs:ed abx:fd aby:f9 izx:e1 izy:f1
sec imp:38
sed imp:f8
sei imp:78
sta zp:85 zpx:95 abs:8d abx:9d aby:99 izx:81 izy:91
stx zp:86 zpy:96 abs:8e
sty zp:84 zpx:94 abs:8c
tax imp:aa
tay imp:a8
tsx imp:ba
txa imp:8a
txs imp:9a
tya imp:98
"""
# opcode: (mnemonic, addressing mode)
OPCODES: dict[int, tuple[str, str]] = {
    int(code, 16): (name, mode)
    for name, *forms in (line.split() for line in _DOCUMENTED.split("\n") if line)
    for mode, code in (form.split(":") for form in forms)
}

# 6502 opcode with the length and operand of each SPU addressing mode, for da65
_STAND_INS = {"imp": 0xEA, "rel": 0x50, "abs": 0x6D}
_STAND_INS |= {"izy": 0xB1, "aby": 0xB9, "abx": 0xBD}

# Register that each mnemonic overwrites; shifts only do so in accumulator mode.
_SETS = {
    **dict.fromkeys(("lda", "adc", "sbc", "and", "ora", "eor", "pla"), "a"),
    **dict.fromkeys(("txa", "tya"), "a"),
    **dict.fromkeys(("ldx", "tax", "tsx", "inx", "dex"), "x"),
    **dict.fromkeys(("ldy", "tay", "iny", "dey"), "y"),
}


@functools.cache
def spu_ops() -> tuple[spuisa.SpuOp, ...]:
    """Instructions of hwref/spu_isa.toml, read on first use."""
    ops, errors = spuisa.load()
    if errors:
        raise ValueError("invalid SPU instructions:\n  " + "\n  ".join(errors))
    return ops


@functools.cache
def spu_opcodes() -> dict[int, tuple[int, str]]:
    """Map each SPU opcode to (6502 stand-in, macro name)."""
    return {op.opcode: (_STAND_INS[op.mode], op.name) for op in spu_ops()}


@dataclass(frozen=True)
class Instruction:
    offset: int
    mnemonic: str
    mode: str
    operand: int  # 0 without an operand

    @property
    def end(self) -> int:
        return self.offset + 1 + MODES[self.mode]

    @property
    def sets(self) -> str:
        """The register this instruction overwrites: "a", "x", "y" or nothing."""
        if self.mnemonic.startswith("spu_"):
            return next(op.sets for op in spu_ops() if op.name == self.mnemonic)
        return "a" if self.mode == "acc" else _SETS.get(self.mnemonic, "")


def swap_opcode(byte: int, swap_name: str) -> int:
    """Apply a VT-family CPU opcode bit-swap to a standard 6502 opcode."""
    if swap_name not in SWAPS:
        raise ValueError(f"unsupported opcode_swap: {swap_name!r}")
    for a, b in SWAPS[swap_name]:
        if (byte >> a ^ byte >> b) & 1:
            byte ^= 1 << a | 1 << b
    return byte


def length(opcode: int) -> int:
    """Instruction length; da65 emits undocumented opcodes as one byte."""
    return 1 + (MODES[OPCODES[opcode][1]] if opcode in OPCODES else 0)


def encodings(mnemonic: str, swap_name: str = "none") -> dict[str, int]:
    """Return {mode: opcode byte as stored in the dump} for one mnemonic."""
    return {
        mode: swap_opcode(op, swap_name)
        for op, (name, mode) in OPCODES.items()
        if name == mnemonic
    }


def decoder(
    swap_name: str = "none", *, spu: bool = False
) -> Callable[[bytes, int], Instruction | None]:
    """Build decode(data, offset) for one opcode encoding.

    It returns None for undocumented opcodes and truncated operands.
    """
    table = {swap_opcode(op, swap_name): form for op, form in OPCODES.items()}
    if spu:
        if SWAPS[swap_name]:
            raise ValueError("SPU code is never opcode-swapped")
        table |= {op.opcode: (op.name, op.mode) for op in spu_ops()}

    def decode(data: bytes, offset: int) -> Instruction | None:
        form = table.get(data[offset]) if offset < len(data) else None
        if form is None:
            return None
        end = offset + 1 + MODES[form[1]]
        if end > len(data):
            return None
        return Instruction(
            offset, *form, int.from_bytes(data[offset + 1 : end], "little")
        )

    return decode
