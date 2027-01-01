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


@dataclass(frozen=True)
class Mode:
    operand_bytes: int
    stand_in: int | None = None  # 6502 opcode that da65 reads in place of an SPU one


@dataclass(frozen=True)
class Mnemonic:
    opcodes: dict[str, int]  # by addressing mode
    sets: str = ""  # register that gets a new value; shifts only do so in mode acc


def _mnemonic(sets: str = "", **opcodes: int) -> Mnemonic:
    return Mnemonic(opcodes, sets)


MODES = {
    "imp": Mode(0, stand_in=0xEA),
    "acc": Mode(0),
    "imm": Mode(1),
    "zp": Mode(1),
    "zpx": Mode(1),
    "zpy": Mode(1),
    "izx": Mode(1),
    "izy": Mode(1, stand_in=0xB1),
    "rel": Mode(1, stand_in=0x50),
    "abs": Mode(2, stand_in=0x6D),
    "abx": Mode(2, stand_in=0xBD),
    "aby": Mode(2, stand_in=0xB9),
    "ind": Mode(2),
}
# The documented 6502 instruction set
MNEMONICS = {
    "adc": _mnemonic(
        sets="a",
        imm=0x69,
        zp=0x65,
        zpx=0x75,
        abs=0x6D,
        abx=0x7D,
        aby=0x79,
        izx=0x61,
        izy=0x71,
    ),
    "and": _mnemonic(
        sets="a",
        imm=0x29,
        zp=0x25,
        zpx=0x35,
        abs=0x2D,
        abx=0x3D,
        aby=0x39,
        izx=0x21,
        izy=0x31,
    ),
    "asl": _mnemonic(acc=0x0A, zp=0x06, zpx=0x16, abs=0x0E, abx=0x1E),
    "bcc": _mnemonic(rel=0x90),
    "bcs": _mnemonic(rel=0xB0),
    "beq": _mnemonic(rel=0xF0),
    "bit": _mnemonic(zp=0x24, abs=0x2C),
    "bmi": _mnemonic(rel=0x30),
    "bne": _mnemonic(rel=0xD0),
    "bpl": _mnemonic(rel=0x10),
    "brk": _mnemonic(imp=0x00),
    "bvc": _mnemonic(rel=0x50),
    "bvs": _mnemonic(rel=0x70),
    "clc": _mnemonic(imp=0x18),
    "cld": _mnemonic(imp=0xD8),
    "cli": _mnemonic(imp=0x58),
    "clv": _mnemonic(imp=0xB8),
    "cmp": _mnemonic(
        imm=0xC9, zp=0xC5, zpx=0xD5, abs=0xCD, abx=0xDD, aby=0xD9, izx=0xC1, izy=0xD1
    ),
    "cpx": _mnemonic(imm=0xE0, zp=0xE4, abs=0xEC),
    "cpy": _mnemonic(imm=0xC0, zp=0xC4, abs=0xCC),
    "dec": _mnemonic(zp=0xC6, zpx=0xD6, abs=0xCE, abx=0xDE),
    "dex": _mnemonic(sets="x", imp=0xCA),
    "dey": _mnemonic(sets="y", imp=0x88),
    "eor": _mnemonic(
        sets="a",
        imm=0x49,
        zp=0x45,
        zpx=0x55,
        abs=0x4D,
        abx=0x5D,
        aby=0x59,
        izx=0x41,
        izy=0x51,
    ),
    "inc": _mnemonic(zp=0xE6, zpx=0xF6, abs=0xEE, abx=0xFE),
    "inx": _mnemonic(sets="x", imp=0xE8),
    "iny": _mnemonic(sets="y", imp=0xC8),
    "jmp": _mnemonic(abs=0x4C, ind=0x6C),
    "jsr": _mnemonic(abs=0x20),
    "lda": _mnemonic(
        sets="a",
        imm=0xA9,
        zp=0xA5,
        zpx=0xB5,
        abs=0xAD,
        abx=0xBD,
        aby=0xB9,
        izx=0xA1,
        izy=0xB1,
    ),
    "ldx": _mnemonic(sets="x", imm=0xA2, zp=0xA6, zpy=0xB6, abs=0xAE, aby=0xBE),
    "ldy": _mnemonic(sets="y", imm=0xA0, zp=0xA4, zpx=0xB4, abs=0xAC, abx=0xBC),
    "lsr": _mnemonic(acc=0x4A, zp=0x46, zpx=0x56, abs=0x4E, abx=0x5E),
    "nop": _mnemonic(imp=0xEA),
    "ora": _mnemonic(
        sets="a",
        imm=0x09,
        zp=0x05,
        zpx=0x15,
        abs=0x0D,
        abx=0x1D,
        aby=0x19,
        izx=0x01,
        izy=0x11,
    ),
    "pha": _mnemonic(imp=0x48),
    "php": _mnemonic(imp=0x08),
    "pla": _mnemonic(sets="a", imp=0x68),
    "plp": _mnemonic(imp=0x28),
    "rol": _mnemonic(acc=0x2A, zp=0x26, zpx=0x36, abs=0x2E, abx=0x3E),
    "ror": _mnemonic(acc=0x6A, zp=0x66, zpx=0x76, abs=0x6E, abx=0x7E),
    "rti": _mnemonic(imp=0x40),
    "rts": _mnemonic(imp=0x60),
    "sbc": _mnemonic(
        sets="a",
        imm=0xE9,
        zp=0xE5,
        zpx=0xF5,
        abs=0xED,
        abx=0xFD,
        aby=0xF9,
        izx=0xE1,
        izy=0xF1,
    ),
    "sec": _mnemonic(imp=0x38),
    "sed": _mnemonic(imp=0xF8),
    "sei": _mnemonic(imp=0x78),
    "sta": _mnemonic(
        zp=0x85, zpx=0x95, abs=0x8D, abx=0x9D, aby=0x99, izx=0x81, izy=0x91
    ),
    "stx": _mnemonic(zp=0x86, zpy=0x96, abs=0x8E),
    "sty": _mnemonic(zp=0x84, zpx=0x94, abs=0x8C),
    "tax": _mnemonic(sets="x", imp=0xAA),
    "tay": _mnemonic(sets="y", imp=0xA8),
    "tsx": _mnemonic(sets="x", imp=0xBA),
    "txa": _mnemonic(sets="a", imp=0x8A),
    "txs": _mnemonic(imp=0x9A),
    "tya": _mnemonic(sets="a", imp=0x98),
}
# opcode: (mnemonic, addressing mode)
OPCODES: dict[int, tuple[str, str]] = {
    opcode: (name, mode)
    for name, mnemonic in MNEMONICS.items()
    for mode, opcode in mnemonic.opcodes.items()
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
    return {op.opcode: (MODES[op.mode].stand_in, op.name) for op in spu_ops()}


@dataclass(frozen=True)
class Instruction:
    offset: int
    mnemonic: str
    mode: str
    operand: int  # 0 without an operand

    @property
    def end(self) -> int:
        return self.offset + 1 + MODES[self.mode].operand_bytes

    @property
    def sets(self) -> str:
        """The register this instruction overwrites: "a", "x", "y" or nothing."""
        if self.mnemonic.startswith("spu_"):
            return next(op.sets for op in spu_ops() if op.name == self.mnemonic)
        return "a" if self.mode == "acc" else MNEMONICS[self.mnemonic].sets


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
    return 1 + MODES[OPCODES[opcode][1]].operand_bytes if opcode in OPCODES else 1


def encodings(mnemonic: str, swap_name: str = "none") -> dict[str, int]:
    """Return {mode: opcode byte as stored in the dump} for one mnemonic."""
    return {
        mode: swap_opcode(op, swap_name)
        for mode, op in MNEMONICS[mnemonic].opcodes.items()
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
        end = offset + 1 + MODES[form[1]].operand_bytes
        if end > len(data):
            return None
        return Instruction(
            offset, *form, int.from_bytes(data[offset + 1 : end], "little")
        )

    return decode
