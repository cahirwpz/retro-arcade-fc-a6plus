"""6502 and VT3xx SPU instruction decoding, and VT-family opcode bit swaps.

da65 supplies the 6502 instruction set, and hwref/spu_isa.toml the SPU additions.
"""

from __future__ import annotations

import functools
import re
import shutil
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from vt369lib import hwdb


@dataclass(frozen=True)
class Mode:
    operand_bytes: int
    syntax: str  # how da65 writes the operand, with N for a number
    stand_in: int | None = None  # 6502 opcode that da65 reads in place of an SPU one


MODES = {
    "imp": Mode(0, "", stand_in=0xEA),
    "acc": Mode(0, "a"),
    "imm": Mode(1, "#N"),
    "zp": Mode(1, "N"),
    "zpx": Mode(1, "N,x"),
    "zpy": Mode(1, "N,y"),
    "izx": Mode(1, "(N,x)"),
    "izy": Mode(1, "(N),y", stand_in=0xB1),
    "rel": Mode(1, "branch N", stand_in=0x50),
    "abs": Mode(2, "N", stand_in=0x6D),
    "abx": Mode(2, "N,x", stand_in=0xBD),
    "aby": Mode(2, "N,y", stand_in=0xB9),
    "ind": Mode(2, "(N)"),
}
# Instructions that give a register a new value; shifts only do so in mode acc.
SETS = {
    "a": ["adc", "and", "eor", "lda", "ora", "pla", "sbc", "txa", "tya"],
    "x": ["dex", "inx", "ldx", "tax", "tsx"],
    "y": ["dey", "iny", "ldy", "tay"],
}


def find_da65() -> str:
    local = hwdb.ROOT / ".venv/bin/da65"
    found = str(local) if local.is_file() else shutil.which("da65")
    if not found:
        raise ValueError("da65 not found; run 'source ./activate'")
    return found


@functools.cache
def documented() -> dict[int, tuple[str, str]]:
    """Map each documented 6502 opcode to (mnemonic, mode), as da65 decodes it."""
    modes = {(mode.syntax, mode.operand_bytes): name for name, mode in MODES.items()}
    with tempfile.TemporaryDirectory() as tmp:
        image = Path(tmp) / "opcodes.bin"
        # $34 and $12 are undocumented, so da65 never takes them for instructions.
        image.write_bytes(b"".join(bytes([op, 0x34, 0x12]) for op in range(256)))
        cmd = [find_da65(), "--cpu", "6502", "--comments", "4", image]
        text = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    line = r"^(?:\w+:)?\s+([a-z]{3}) *(.*?) *; \w{4} (\w\w)((?: \w\w)*)  "
    found = {}
    for name, operand, opcode, rest in re.findall(line, text, re.M):
        syntax = re.sub(r"(?:L|\$)\w+", "N", operand)
        if name[0] == "b" and name not in ("bit", "brk"):
            syntax = f"branch {syntax}"
        found[int(opcode, 16)] = (name, modes[syntax, len(rest) // 3])
    return found


@functools.cache
def spu_ops() -> dict[str, dict]:
    """Instructions of hwref/spu_isa.toml, by macro name."""
    return hwdb.read("spu_isa.toml")["op"]


@functools.cache
def spu_opcodes() -> dict[int, tuple[int, str]]:
    """Map each SPU opcode to (6502 stand-in, macro name)."""
    return {
        op["opcode"]: (MODES[op["mode"]].stand_in, name)
        for name, op in spu_ops().items()
    }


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
        if self.mode == "acc":
            return "a"
        if self.mnemonic in spu_ops():
            return spu_ops()[self.mnemonic].get("sets", "")
        return next((reg for reg, names in SETS.items() if self.mnemonic in names), "")


@functools.cache
def _swapped_bits(swap_name: str) -> list[tuple[int, int]]:
    """Read the pairs of data bits from a name such as d6_d7_d1_d2."""
    if swap_name != "none" and not re.fullmatch(
        r"d[0-7]_d[0-7](_d[0-7]_d[0-7])*", swap_name
    ):
        raise ValueError(f"opcode swap {swap_name!r} does not look like d1_d4")
    pairs = re.findall(r"d(\d)_d(\d)", swap_name)
    return [(int(a), int(b)) for a, b in pairs]


def swap_opcode(byte: int, swap_name: str) -> int:
    """Apply a VT-family CPU opcode bit-swap to a standard 6502 opcode."""
    for a, b in _swapped_bits(swap_name):
        if (byte >> a ^ byte >> b) & 1:
            byte ^= 1 << a | 1 << b
    return byte


def length(opcode: int) -> int:
    """Instruction length; da65 emits undocumented opcodes as one byte."""
    known = documented()
    return 1 + (MODES[known[opcode][1]].operand_bytes if opcode in known else 0)


def encodings(mnemonic: str, swap_name: str = "none") -> dict[str, int]:
    """Return {mode: opcode byte as stored in the dump} for one mnemonic."""
    return {
        mode: swap_opcode(op, swap_name)
        for op, (name, mode) in documented().items()
        if name == mnemonic
    }


def decoder(
    swap_name: str = "none", *, spu: bool = False
) -> Callable[[bytes, int], Instruction | None]:
    """Build decode(data, offset) for one opcode encoding.

    It returns None for undocumented opcodes and truncated operands.
    """
    table = {swap_opcode(op, swap_name): form for op, form in documented().items()}
    if spu:
        if swap_name != "none":
            raise ValueError("SPU code is never opcode-swapped")
        table |= {op["opcode"]: (name, op["mode"]) for name, op in spu_ops().items()}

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
