"""Check regs/memory.toml and render the address-space map from it.

regs.py calls this module: `generate` writes the outputs and `check` compares them.
  src/inc/memory.inc      main-CPU and PPU regions, SPU mailbox and ROM entry points
  src/inc/spu_memory.inc  SPU regions
  docs/memory-map.md      the tables between the `generated` markers
Mailbox names take their address from disasm/vt369/spu_ram.inc, and entry points
from disasm/vt369/spu_rom.info, so neither address is written twice.
"""

from __future__ import annotations

import itertools
import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from vt369lib import disasm
from vt369lib.levels import LEVELS

SCHEMA_VERSION = 2
SOURCE = "memory.toml"
BUSES = {"cpu": "Main CPU", "ppu": "PPU", "spu": "SPU"}
KINDS = frozenset({"ram", "rom", "registers", "window"})
TOP_KEYS = frozenset({"schema_version", "region", "host", "entry"})
REQUIRED = {"bus": str, "start": int, "end": int, "kind": str, "desc": str}
REQUIRED |= {"evidence": str}
OPTIONAL = {"doc": str, "proof": list, "note": str, "downgrade": str}
OPTIONAL |= {"mirror": str, "part_of": str, "in_table": bool}
IDENT_RE = re.compile(r"[A-Z][A-Z0-9_]*")
_EQUATE_RE = re.compile(r"^([A-Z][A-Z0-9_]*)\s*=\s*\$([0-9A-Fa-f]+)", re.M)
_MARKER = "<!-- {edge} generated from regs/memory.toml: {bus} -->"


@dataclass(frozen=True)
class Region:
    name: str
    bus: str
    start: int
    end: int
    kind: str
    desc: str
    evidence: str
    doc: str = ""
    proof: tuple[str, ...] = ()
    note: str = ""
    downgrade: str = ""
    mirror: str = ""
    part_of: str = ""
    in_table: bool = False

    @property
    def size(self) -> int:
        return self.end - self.start + 1

    def holds(self, start: int, end: int) -> bool:
        return self.start <= start <= end <= self.end


@dataclass(frozen=True)
class Symbol:
    name: str
    addr: int
    desc: str


@dataclass(frozen=True)
class MemoryMap:
    regions: tuple[Region, ...] = ()
    hosts: tuple[Symbol, ...] = ()
    entries: tuple[Symbol, ...] = ()

    def on(self, bus: str) -> list[Region]:
        found = [r for r in self.regions if r.bus == bus]
        return sorted(found, key=lambda r: (r.start, -r.end))

    def symbols(self, bus: str) -> set[str]:
        """Equates that the generated header of this bus defines."""
        names = {n for r in self.on(bus) for n in (r.name, f"{r.name}_END")}
        if bus == "cpu":
            names |= {s.name for s in (*self.hosts, *self.entries)}
        return names


def _region(name: str, raw: object, errors: list[str]) -> Region | None:
    ctx = f"{SOURCE}: {name}"
    if not IDENT_RE.fullmatch(name) or not isinstance(raw, dict):
        errors.append(f"{ctx}: region needs an upper-case name and a table")
        return None
    bad = len(errors)
    for key in sorted(set(raw) - REQUIRED.keys() - OPTIONAL.keys()):
        errors.append(f"{ctx}: unexpected key {key!r}")
    for key, kind in (REQUIRED | OPTIONAL).items():
        if key not in raw:
            if key in REQUIRED:
                errors.append(f"{ctx}: missing {key}")
        elif type(raw[key]) is not kind:
            errors.append(f"{ctx}: {key} must be {kind.__name__}")
    if len(errors) > bad:
        return None
    region = Region(name=name, **(raw | {"proof": tuple(raw.get("proof", ()))}))
    if region.bus not in BUSES:
        errors.append(f"{ctx}: invalid bus {region.bus!r}")
    if region.kind not in KINDS:
        errors.append(f"{ctx}: invalid kind {region.kind!r}")
    if region.evidence not in LEVELS:
        errors.append(f"{ctx}: invalid evidence {region.evidence!r}")
    if not 0 <= region.start <= region.end <= 0xFFFF:
        errors.append(f"{ctx}: invalid range")
    return region if len(errors) == bad else None


def _check_layout(regions: dict[str, Region], errors: list[str]) -> None:
    """Check nesting, overlaps and mirrors."""
    tops: list[Region] = []
    for r in regions.values():
        ctx = f"{SOURCE}: {r.name}"
        if r.part_of:
            whole = regions.get(r.part_of)
            if whole is None or whole.bus != r.bus or not whole.holds(r.start, r.end):
                errors.append(f"{ctx}: not inside part_of {r.part_of!r}")
        else:
            tops.append(r)
        if r.mirror:
            other = regions.get(r.mirror)
            if other is None or other.bus == r.bus:
                errors.append(f"{ctx}: mirror {r.mirror!r} must be on another bus")
            elif other.size != r.size:
                errors.append(f"{ctx}: size differs from mirror {r.mirror}")
            elif other.mirror not in ("", r.name):
                errors.append(f"{ctx}: {r.mirror} mirrors {other.mirror} instead")
    tops.sort(key=lambda r: (r.bus, r.start))
    for a, b in itertools.pairwise(tops):
        if a.bus == b.bus and b.start <= a.end:
            errors.append(f"{SOURCE}: {a.name} overlaps {b.name}; use part_of")


def _host_symbols(
    raw: dict, regions: dict[str, Region], spu_ram: Path, errors: list[str]
) -> list[Symbol]:
    """Move SPU shared-RAM addresses to the main CPU's window."""
    spu = regions.get("SPU_SHARED_RAM")
    cpu = regions.get("VT_SPU_RAM")
    if raw and (spu is None or cpu is None):
        errors.append(f"{SOURCE}: host names need SPU_SHARED_RAM and VT_SPU_RAM")
        return []
    text = spu_ram.read_text(encoding="utf-8") if spu_ram.is_file() else ""
    labels = {m[1]: int(m[2], 16) for m in _EQUATE_RE.finditer(text)}
    out = []
    for name, item in raw.items():
        ctx = f"{SOURCE}: {name}"
        addr = item.get("spu", labels.get(item.get("of", "")))
        if addr is None or set(item) not in ({"of", "desc"}, {"spu", "desc"}):
            errors.append(f"{ctx}: needs desc and a known 'of' label or 'spu' address")
        elif not spu.holds(addr, addr):
            errors.append(f"{ctx}: ${addr:04X} is outside SPU_SHARED_RAM")
        else:
            out.append(Symbol(name, addr - spu.start + cpu.start, item["desc"]))
    return out


def _entry_symbols(raw: dict, spu_rom: Path, errors: list[str]) -> list[Symbol]:
    labels = {}
    if spu_rom.is_file():
        labels = {lbl.name: lbl.addr for lbl in disasm.parse_segment(spu_rom).labels}
    out = []
    for name, item in raw.items():
        if set(item) != {"label", "desc"} or item["label"] not in labels:
            errors.append(f"{SOURCE}: {name}: needs desc and a known 'label'")
        else:
            out.append(Symbol(name, labels[item["label"]], item["desc"]))
    return out


def load(root: Path) -> tuple[MemoryMap, list[str]]:
    """Parse root/regs/memory.toml; without the file the map is empty."""
    path = root / "regs" / SOURCE
    if not path.is_file():
        return MemoryMap(), []
    try:
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return MemoryMap(), [f"{SOURCE}: failed to parse TOML: {exc}"]
    errors = [f"{SOURCE}: unexpected key {k!r}" for k in sorted(set(doc) - TOP_KEYS)]
    if doc.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"{SOURCE}: schema_version must be {SCHEMA_VERSION}")
    parsed = [_region(n, raw, errors) for n, raw in doc.get("region", {}).items()]
    regions = {r.name: r for r in parsed if r is not None}
    _check_layout(regions, errors)
    vt369 = root / "disasm" / "vt369"
    hosts = _host_symbols(doc.get("host", {}), regions, vt369 / "spu_ram.inc", errors)
    entries = _entry_symbols(doc.get("entry", {}), vt369 / "spu_rom.info", errors)
    return MemoryMap(tuple(regions.values()), tuple(hosts), tuple(entries)), errors


def check_registers(
    memory: MemoryMap, registers: Iterable[tuple[str, str, int]]
) -> list[str]:
    """Report (name, bus, address) registers outside every register region."""
    if not memory.regions:
        return []
    blocks = [r for r in memory.regions if r.kind == "registers"]
    return [
        f"{SOURCE}: no registers region on bus {bus!r} holds {name} (${addr:04X})"
        for name, bus, addr in registers
        if not any(b.bus == bus and b.holds(addr, addr) for b in blocks)
    ]


def _equates(rows: list[tuple[str, int, str]]) -> list[str]:
    width = max(len(name) for name, _, _ in rows)
    return [f"{name:<{width}} = ${addr:04X} ; {desc}" for name, addr, desc in rows]


def _header(banner: str, guard: str, title: str, blocks: dict[str, list]) -> str:
    lines = [banner, f"; {title}", "", f".ifndef {guard}", f"{guard} = 1"]
    for head, rows in blocks.items():
        if rows:
            lines += ["", f"; --- {head} ---", *_equates(rows)]
    return "\n".join([*lines, "", ".endif", ""])


def render_headers(memory: MemoryMap, prefix: str) -> dict[str, str]:
    """Return {file name: text} for the ca65 headers."""
    if not memory.regions:
        return {}

    def rows(bus: str) -> list[tuple[str, int, str]]:
        out = []
        for r in memory.on(bus):
            out.append((r.name, r.start, r.desc))
            out.append((f"{r.name}_END", r.end, f"last byte of {r.name}"))
        return out

    def symbols(items: tuple[Symbol, ...]) -> list[tuple[str, int, str]]:
        return [(s.name, s.addr, s.desc) for s in items]

    banner = f"{prefix}{SOURCE} by tools/regs.py — do not edit."
    return {
        "memory.inc": _header(
            banner,
            "__MEMORY_INC__",
            "VT369 address spaces as the main CPU and the PPU see them.",
            {
                "Main-CPU regions": rows("cpu"),
                "PPU regions": rows("ppu"),
                "SPU mailbox, main-CPU addresses": symbols(memory.hosts),
                "SPU ROM entry points, SPU addresses": symbols(memory.entries),
            },
        ),
        "spu_memory.inc": _header(
            banner,
            "__SPU_MEMORY_INC__",
            "VT369 address space as the SPU sees it.",
            {"SPU regions": rows("spu")},
        ),
    }


def _table(memory: MemoryMap, bus: str, number: int) -> str:
    lines = [
        f"**Table {number}.** {BUSES[bus]} address space",
        "",
        "| Range | Name | Role | Evidence |",
        "| --- | --- | --- | --- |",
    ]
    for r in memory.on(bus):
        if r.part_of and not r.in_table:
            continue
        # Console runs are for the TOML reader; the label says enough here.
        proof = "" if r.evidence == "observed" else ", ".join(r.proof)
        proof = "; ".join(filter(None, (LEVELS[r.evidence], proof, r.note)))
        span = f"`${r.start:04X}–${r.end:04X}`"
        role = r.doc or r.desc[:1].upper() + r.desc[1:]
        lines.append(f"| {span} | `{r.name}` | {role} | {proof} |")
    return "\n".join(lines)


def render_doc(memory: MemoryMap, text: str) -> str:
    """Replace the generated tables of docs/memory-map.md."""
    for number, bus in enumerate(BUSES, 1):
        begin = _MARKER.format(edge="begin", bus=bus)
        end = _MARKER.format(edge="end", bus=bus)
        if text.count(begin) != 1 or text.count(end) != 1:
            raise ValueError(f"memory-map.md: needs one pair of {bus} markers")
        head, _, rest = text.partition(begin)
        _, _, tail = rest.partition(end)
        text = f"{head}{begin}\n\n{_table(memory, bus, number)}\n\n{end}{tail}"
    return text
