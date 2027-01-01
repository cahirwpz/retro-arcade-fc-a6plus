#!/usr/bin/env python3
"""Generate the headers in src/inc/ from hwref/, and decode register values.

  generate             write the headers
  check                check hwref/, and that the headers are up to date
  decode REG VALUE     name the bits of a value: decode VT_EXT_VID1 '$0F'

src/inc/vt369.inc is for main-CPU code and src/inc/spu_hw.inc for SPU code.
src/inc/regs/ holds the register addresses alone, for da65, which would take
a bit mask for an address.
"""

from __future__ import annotations

import argparse
import re
import sys
from collections.abc import Iterable
from pathlib import Path

from vt369lib import hwdb

INC = Path("src/inc")
BANNER = "; Generated from hwref/ by tools/hwref.py; do not edit."
Row = tuple[str, str, str]  # name, value, comment

# Addressing mode of an SPU instruction: (macro parameter, macro body)
_WORD = ("addr", (".byte   {op}", ".word   addr"))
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


def _number(value: int, fmt: str = "") -> str:
    if fmt == "bin8":
        return f"%{value:08b}"
    if fmt == "dec":
        return str(value)
    return f"${value:04X}" if fmt == "hex16" or value > 0xFF else f"${value:02X}"


def _comments(note: str | list[str]) -> list[str]:
    lines = note.splitlines() if isinstance(note, str) else note
    return [f"; {line}".rstrip() for line in lines]


def _block(title: str, rows: Iterable[Row], note: str | list[str] = "") -> list[str]:
    rows = list(rows)
    if not rows:
        return []
    names, values = (max(len(r[i]) for r in rows) for i in (0, 1))
    return [
        "",
        f"; --- {title} ---",
        *_comments(note),
        *(f"{n:<{names}} = {v:<{values}} ; {d}".rstrip(" ;") for n, v, d in rows),
    ]


def _addresses(regs: Iterable[dict]) -> list[Row]:
    ordered = sorted(regs, key=lambda r: r["addr"])
    return [(r["name"], f"${r['addr']:04X}", r["desc"]) for r in ordered]


def _bits(spec: dict) -> list[Row]:
    """Values, masks and presets of one register or shared group."""
    rows = []
    for field in spec.get("fields", ()):
        fmt = field.get("format") or ("" if field["mask"] == 0xFF else "bin8")
        named = [(v["name"], v["value"], v) for v in field.get("values", ())]
        named += [
            (field[k], field["mask"], field)
            for k in ("name", "mask_name")
            if k in field
        ]
        rows += [(n, _number(v, fmt), item.get("desc", "")) for n, v, item in named]
    return rows + [_expression(p) for p in spec.get("presets", ())]


def _expression(const: dict) -> Row:
    expr = const.get("expr", "")
    if "value" in const:
        expr = _number(const["value"], const.get("format", ""))
    elif isinstance(expr, list):
        expr = " | ".join(expr)
    return const["name"], expr, const.get("desc", "")


def _module(name: str, doc: dict) -> list[str]:
    lines = ["", f"; ===== hwref/regs/{name}.toml =====", *_comments(doc["header"])]
    for shared in doc.get("shared_fields", {}).values():
        lines += _block(shared["title"], _bits(shared), shared.get("note", ""))
    for reg_name, reg in doc["reg"].items():
        title = f"{reg_name} (${reg['addr']:04X})"
        lines += _block(title, _bits(reg), reg.get("note", ""))
    for section in doc.get("sections", ()):
        rows = [_expression(c) for c in section["consts"]]
        lines += _block(section["title"], rows, section.get("note", ""))
    return lines


def _regions(hw: hwdb.Hwref, *buses: str) -> list[str]:
    lines = ["", "; ===== hwref/memory.toml ====="]
    for bus in buses:
        found = [(n, r) for n, r in hw.memory["region"].items() if r["bus"] == bus]
        rows = []
        for name, region in sorted(found, key=lambda i: (i[1]["start"], -i[1]["end"])):
            rows.append((name, f"${region['start']:04X}", region["desc"]))
            rows.append((f"{name}_END", f"${region['end']:04X}", f"end of {name}"))
        lines += _block(f"{bus.upper()} address space", rows)
    return lines


def _mailbox(hw: hwdb.Hwref, root: Path) -> list[str]:
    """Main-CPU names for SPU RAM and ROM labels that disasm/vt369/ defines."""
    maps = root / "disasm/vt369"
    ram = dict(
        re.findall(r"^(\w+)\s*=\s*\$(\w+)", (maps / "spu_ram.inc").read_text(), re.M)
    )
    rom = dict(
        re.findall(r'NAME "(\w+)";\s*ADDR \$(\w+)', (maps / "spu_rom.info").read_text())
    )
    region = hw.memory["region"]
    shift = region["VT_SPU_RAM"]["start"] - region["SPU_SHARED_RAM"]["start"]
    hosts = [
        (name, item["spu"] if "spu" in item else int(ram[item["of"]], 16), item["desc"])
        for name, item in hw.memory["host"].items()
    ]
    return [
        *_block(
            "SPU mailbox, main-CPU addresses",
            [(name, f"${addr + shift:04X}", desc) for name, addr, desc in hosts],
        ),
        *_block(
            "SPU ROM entry points, SPU addresses",
            [
                (name, f"${rom[item['label']]}", item["desc"])
                for name, item in hw.memory["entry"].items()
            ],
        ),
    ]


def _macros(hw: hwdb.Hwref) -> list[str]:
    lines = ["", "; ===== hwref/spu_isa.toml ====="]
    lines += ["; Assemble with ca65 --cpu 6502. Never use 65C02: its phx, phy, plx and"]
    lines += [
        "; ply have other opcodes, and the SPU uses $5A and $7A for the data bank."
    ]
    for name, op in hw.spu_ops.items():
        param, body = MACROS[op["mode"]]
        code = f"${op['opcode']:02X}"
        head = f".macro {name} {param}".rstrip()
        lines += [
            "",
            *_comments(op.get("note", "")),
            f"{head:<32}; {code}: {op['desc']}",
        ]
        lines += [f"        {line.format(op=code, name=name)}" for line in body]
        lines.append(".endmacro")
    return lines


def render(hw: hwdb.Hwref, root: Path) -> dict[Path, str]:
    """Return {path below root: text} of every generated header."""
    files = {}
    for bus, header, addresses in (
        ("cpu", "vt369.inc", "regs/cpu_all.inc"),
        ("spu", "spu_hw.inc", "regs/spu.inc"),
    ):
        lines = [BANNER, f"; Register addresses of the {bus.upper()} bus, for da65."]
        files[addresses] = lines + _block(
            "Registers", _addresses(hw.on_bus(bus).values())
        )
        guard = f"__{header.partition('.')[0].upper()}_INC__"
        lines = [BANNER, "", f".ifndef {guard}", f"{guard} = 1", ""]
        lines.append(f'.include "{addresses}"')
        ports = [r for r in hw.regs.values() if r["bus"] == bus and r["addr"] >= 0x8000]
        lines += _block("Registers that overlap PRG ROM", _addresses(ports))
        for name, doc in hw.modules.items():
            if doc["bus"] == bus:
                lines += _module(name, doc)
        if bus == "cpu":
            lines += _regions(hw, "cpu", "ppu") + _mailbox(hw, root)
        else:
            lines += _regions(hw, "spu") + _macros(hw)
        files[header] = [*lines, "", ".endif"]
    return {INC / name: "\n".join(lines) + "\n" for name, lines in files.items()}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate")
    sub.add_parser("check")
    dec = sub.add_parser("decode")
    dec.add_argument("reg", help="register name, or main-CPU address such as $201D")
    dec.add_argument("value", help="hexadecimal byte, such as $0F")
    args = parser.parse_args(argv)
    try:
        hw = hwdb.load()
        if args.command == "decode":
            reg = hwdb.find_reg(hw, args.reg)
            value = int(args.value.removeprefix("$"), 16)
            print(
                reg["name"], "=", hwdb.decode(hw.fields(reg), value) or "no bit names"
            )
            return 0
        stale = []
        for path, text in render(hw, hwdb.ROOT).items():
            path = hwdb.ROOT / path
            if not path.is_file() or path.read_text(encoding="utf-8") != text:
                stale.append(path)
                if args.command == "generate":
                    path.write_text(text, encoding="utf-8")
        for path in stale:
            print(f"{'wrote' if args.command == 'generate' else 'stale'}: {path}")
        return int(bool(stale) and args.command == "check")
    except ValueError as exc:
        print(f"hwref: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
