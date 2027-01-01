"""Load the hardware reference in hwref/ and check what ca65 cannot.

The facts stay plain dicts, as tomllib returns them; each TOML file documents its keys.
"""

from __future__ import annotations

import functools
import hashlib
import itertools
import tomllib
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

# Evidence level: kind of source that its proof must cite (docs/references.md)
LEVELS = {
    "unconfirmed": None,
    "emulator": "emulator",
    "nes": None,
    "dump": "dump",
    "observed": "run",
}


@dataclass(frozen=True)
class Hwref:
    modules: dict[str, dict]  # hwref/regs/<name>.toml
    regs: dict[str, dict]  # registers, with their "name", "module" and "bus"
    memory: dict[str, dict]
    spu_ops: dict[str, dict]
    sources: dict[str, dict]
    consoles: dict[str, dict]

    def on_bus(self, bus: str) -> dict[int, dict]:
        """Registers by address, without MMC3 ports, which overlap PRG ROM."""
        regs = (r for r in self.regs.values() if r["bus"] == bus and r["addr"] < 0x8000)
        return {r["addr"]: r for r in regs}

    def fields(self, reg: dict) -> list[dict]:
        """Bit fields of a register, with those that it shares with others."""
        shared = self.modules[reg["module"]].get("shared_fields", {})
        used = (shared[key]["fields"] for key in reg.get("use_fields", ()))
        return [*reg.get("fields", ()), *itertools.chain(*used)]

    def identify(self, data: bytes) -> dict | None:
        """The entry of hwref/sources.toml for a dump, if it is a known one."""
        sha1 = hashlib.sha1(data).hexdigest()
        return next((s for s in self.sources.values() if s.get("sha1") == sha1), None)


def read(name: str, root: Path = ROOT) -> dict:
    return tomllib.loads((root / "hwref" / name).read_text(encoding="utf-8"))


def _check_fields(name: str, fields: list[dict]) -> list[str]:
    errors, used = [], 0
    for field in fields:
        if used & field["mask"]:
            errors.append(f"{name}: mask ${field['mask']:02X} overlaps another field")
        used |= field["mask"]
        errors += [
            f"{name}: {v['name']} has bits outside mask ${field['mask']:02X}"
            for v in field.get("values", ())
            if v["value"] & ~field["mask"]
        ]
    return errors


def _check_claim(name: str, claim: dict, sources: dict[str, dict]) -> list[str]:
    """Check the label of a register, bit field, region or instruction."""
    level, proof = claim.get("evidence"), claim.get("proof", [])
    if level not in LEVELS:
        return [f"{name}: unknown evidence {level!r}"]
    if unknown := [ref for ref in proof if ref not in sources]:
        return [f"{name}: unknown source {', '.join(unknown)}"]
    kind = LEVELS[level]
    if kind and kind not in (sources[ref]["kind"] for ref in proof):
        return [f"{name}: evidence {level!r} needs a proof of kind {kind!r}"]
    return []


def check(hw: Hwref) -> list[str]:
    errors = []
    seen: dict[tuple[str, int], str] = {}
    for name, reg in hw.regs.items():
        other = seen.setdefault((reg["bus"], reg["addr"]), name)
        if other != name:
            errors.append(f"{name}: same address as {other}")
        errors += _check_fields(name, reg.get("fields", []))
        for field in reg.get("fields", ()):
            if "evidence" in field:
                errors += _check_claim(
                    f"{name} ${field['mask']:02X}", field, hw.sources
                )
    for name, claim in (hw.regs | hw.memory["region"] | hw.spu_ops).items():
        errors += _check_claim(name, claim, hw.sources)
    for ref, source in hw.sources.items():
        if source["kind"] == "dump" and source["console"] not in hw.consoles:
            errors.append(f"{ref}: {source['console']} is not in consoles.toml")
    return errors


@functools.cache
def load(root: Path = ROOT) -> Hwref:
    """Read all of hwref/; raise ValueError for a contradiction in it."""
    modules = {
        path.stem: read(f"regs/{path.name}", root)
        for path in sorted((root / "hwref/regs").glob("*.toml"))
    }
    regs: dict[str, dict] = {}
    for module, doc in modules.items():
        for name, reg in doc["reg"].items():
            if name in regs:
                raise ValueError(f"{name}: defined in {regs[name]['module']}, {module}")
            regs[name] = reg | {"name": name, "module": module, "bus": doc["bus"]}
    memory, ops = read("memory.toml", root), read("spu_isa.toml", root)["op"]
    sources, consoles = read("sources.toml", root), read("consoles.toml", root)
    hw = Hwref(modules, regs, memory, ops, sources, consoles)
    if errors := check(hw):
        raise ValueError("invalid hwref/:\n  " + "\n  ".join(errors))
    return hw


def decode(fields: list[dict], value: int) -> str | None:
    """Name the bits of a register value; None if the register has no such names."""
    for field in fields:
        for entry in field.get("values", ()) if field["mask"] == 0xFF else ():
            if entry["value"] == value:
                return entry["name"]
    parts, rest = [], value
    named = [f for f in fields if f["mask"] != 0xFF]
    for field in sorted(named, key=lambda f: -f["mask"]):
        mask, mask_name = field["mask"], field.get("mask_name")
        part, rest = value & mask, rest & ~mask
        names = [v["name"] for v in field.get("values", ()) if v["value"] == part]
        if names:
            parts.append(names[0])
        elif "values" in field or "name" not in field:
            if part and (mask_name or "values" in field):
                parts.append(f"{mask_name or f'mask${mask:02X}'}=${part:02X}")
        elif part == mask:
            parts.append(field["name"])
    if not named:
        return None
    if rest:
        parts.append(f"unk=${rest:02X}")
    return " | ".join(parts) or "0"


def find_reg(hw: Hwref, text: str) -> dict:
    """Look a register up by name, or by address such as $201D on the main CPU."""
    if text.upper() in hw.regs:
        return hw.regs[text.upper()]
    try:
        return hw.on_bus("cpu")[int(text.removeprefix("$"), 16)]
    except (KeyError, ValueError):
        raise ValueError(f"unknown register {text!r}") from None
