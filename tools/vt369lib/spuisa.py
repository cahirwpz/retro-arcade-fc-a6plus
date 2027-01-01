"""Check hwref/spu_isa.toml and render the ca65 macros of the SPU instructions.

hwgen.py writes the macros to src/inc/spu_isa.inc. opcodes.py decodes the same
instructions, so neither side repeats an opcode.
"""

from __future__ import annotations

import re
import tomllib
from dataclasses import dataclass
from pathlib import Path

from vt369lib import paths
from vt369lib.levels import LEVELS, Claim

SCHEMA_VERSION = 2
SOURCE = "spu_isa.toml"
HEADER = "spu_isa.inc"
REQUIRED = {"opcode": int, "mode": str, "desc": str, "evidence": str}
OPTIONAL = {"sets": str, "note": list, "proof": list, "downgrade": str}
_NAME_RE = re.compile(r"spu_[a-z_]+")
_WORD = ("addr", (".byte   {op}", ".word   addr"))
# Addressing mode: (macro parameter, macro body)
MACROS = {
    "imp": ("", (".byte   {op}",)),
    "abs": _WORD,
    "abx": _WORD,
    "aby": _WORD,
    "izy": (
        "zp",
        (
            '.assert (zp) >= 0 && (zp) <= $FF, error, "{name} requires ZP pointer"',
            ".byte   {op}, <(zp)",
        ),
    ),
    "rel": (
        "target",
        (
            ".assert (target) - (* + 2) >= -128 && (target) - (* + 2) <= 127, "
            'error, "{name} out of range"',
            ".byte   {op}",
            ".byte   <((target) - (* + 1)) ; a label here would end the @label scope",
        ),
    ),
}


@dataclass(frozen=True)
class SpuOp:
    name: str
    opcode: int
    mode: str
    claim: Claim
    sets: str = ""  # register that gets a new value
    note: tuple[str, ...] = ()


def _op(name: str, raw: dict, errors: list[str]) -> SpuOp | None:
    ctx, bad = f"{SOURCE}: {name}", len(errors)
    if not _NAME_RE.fullmatch(name):
        errors.append(f"{ctx}: name must look like spu_abc")
    types = REQUIRED | OPTIONAL
    errors += [f"{ctx}: unexpected key {k!r}" for k in sorted(raw.keys() - types)]
    errors += [f"{ctx}: missing {k}" for k in REQUIRED if k not in raw]
    errors += [
        f"{ctx}: {key} must be {kind.__name__}"
        for key, kind in types.items()
        if key in raw and type(raw[key]) is not kind
    ]
    if len(errors) > bad:
        return None
    if not 0 <= raw["opcode"] <= 0xFF:
        errors.append(f"{ctx}: opcode must fit one byte")
    if raw["mode"] not in MACROS:
        errors.append(f"{ctx}: invalid mode {raw['mode']!r}")
    if raw["evidence"] not in LEVELS:
        errors.append(f"{ctx}: invalid evidence {raw['evidence']!r}")
    if raw.get("sets", "a") not in ("a", "x", "y"):
        errors.append(f"{ctx}: sets must be a, x or y")
    proof, why = tuple(raw.get("proof", ())), raw.get("downgrade", "")
    claim = Claim(raw["evidence"], proof, why, raw["desc"])
    note = tuple(raw.get("note", ()))
    op = SpuOp(name, raw["opcode"], raw["mode"], claim, raw.get("sets", ""), note)
    return op if len(errors) == bad else None


def load(root: Path = paths.REPO_ROOT) -> tuple[tuple[SpuOp, ...], list[str]]:
    """Parse root/hwref/spu_isa.toml; without the file there are no instructions."""
    path = root / paths.HWREF / SOURCE
    if not path.is_file():
        return (), []
    try:
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return (), [f"{SOURCE}: failed to parse TOML: {exc}"]
    errors = [
        f"{SOURCE}: unexpected key {k!r}"
        for k in sorted(doc.keys() - {"schema_version", "op"})
    ]
    if doc.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"{SOURCE}: schema_version must be {SCHEMA_VERSION}")
    parsed = [_op(name, raw, errors) for name, raw in doc.get("op", {}).items()]
    ops = tuple(op for op in parsed if op is not None)
    names: dict[int, str] = {}
    for op in ops:
        if names.setdefault(op.opcode, op.name) != op.name:
            errors.append(
                f"{SOURCE}: {op.name}: ${op.opcode:02X} is {names[op.opcode]}"
            )
    return ops, errors


def render(ops: tuple[SpuOp, ...], prefix: str) -> dict[str, str]:
    """Return {file name: text} for the macro header."""
    if not ops:
        return {}
    lines = [
        f"{prefix}{SOURCE} by tools/hwref.py — do not edit.",
        "; Macros for the instructions that the VT369 SPU adds to the 6502.",
        "; Assemble with ca65 --cpu 6502. Never use 65C02: its phx, phy, plx and ply",
        "; have other opcodes, and the SPU uses $5A and $7A for the data bank.",
        "",
        ".ifndef __SPU_ISA_INC__",
        "__SPU_ISA_INC__ = 1",
    ]
    for op in ops:
        param, body = MACROS[op.mode]
        code = f"${op.opcode:02X}"
        head = f".macro {op.name} {param}".rstrip()
        operand = {"": "", "addr": " lo hi"}.get(param, f" {param}")
        lines += ["", *(f"; {line}" for line in op.note)]
        lines.append(f"{head:<32}; {code}{operand}: {op.claim.desc}")
        lines += [f"        {line.format(op=code, name=op.name)}" for line in body]
        lines.append(".endmacro")
    return {HEADER: "\n".join([*lines, "", ".endif", ""])}
