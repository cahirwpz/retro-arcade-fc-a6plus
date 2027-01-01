#!/usr/bin/env python3
"""Check that Markdown names registers and regions instead of their addresses.

Usage: regnames.py FILE.md|DIR...

Prints `file:line: address: detail` for each violation and exits 1 if any.
A directory stands for every `.md` file below it. regs/*.toml owns the addresses,
so a page must write `VT_CPU_CTRL`, not `$411C`, and `VT_WRAM`, not `$6000-$7FFF`.
Flagged are:
  - the address of a register, or a range with a register at both ends
  - a range that is exactly one region of regs/memory.toml
  - the first address of a window region, such as `$5000`
memory-map.md is about addresses, so it may use any range. Write PPU addresses as
PPU `$2000`. Code blocks do not count, nor do registers that overlap PRG ROM (MMC3).
"""

import argparse
import re
import sys
from collections.abc import Iterator
from pathlib import Path

from markdown_it.token import Token
from mdtools import line_of, read

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import regs  # noqa: E402
from vt369lib import memmap  # noqa: E402

ADDRESS_MAP = "memory-map.md"
_ADDR_RE = re.compile(r"\$([0-9A-Fa-f]{4})\b(?:[–-]\$?([0-9A-Fa-f]{4})\b)?")


Names = dict[tuple[int, int], str]


def address_names(
    db: regs.RegDatabase, memory: memmap.MemoryMap
) -> tuple[Names, Names]:
    """Map (first, last) addresses to names, for the PPU bus and for the rest."""
    found: tuple[dict, dict] = ({}, {})
    for mod in db.modules:
        if mod.emit_regs_inc:
            for reg in mod.regs:
                found[1].setdefault((reg.addr, reg.addr), []).append(reg.name)
    for region in memory.regions:
        names = found[region.bus != "ppu"]
        names.setdefault((region.start, region.end), []).append(region.name)
        if region.kind == "window":
            names.setdefault((region.start, region.start), []).append(region.name)
    ppu, other = ({k: "/".join(v) for k, v in names.items()} for names in found)
    return ppu, other


def _spans(tokens: list[Token]) -> Iterator[tuple[int, str, bool]]:
    """Yield (line, text, follows "PPU") for prose and code spans."""
    for token in tokens:
        if token.type != "inline":
            continue
        line, before = line_of(token), ""
        for child in token.children or []:
            if child.type in ("softbreak", "hardbreak"):
                line += 1
            elif child.type in ("text", "code_inline"):
                yield line, child.content, before.rstrip().endswith("PPU")
                before = child.content


def _suggest(first: int, last: int | None, names: Names) -> str:
    """The name to use for an address or range, or nothing if it is fine."""
    if last is None:
        return names.get((first, first), "")
    ends = [names.get((end, end), "") for end in (first, last)]
    return names.get((first, last), "") or (" to ".join(ends) if all(ends) else "")


def check(path: Path, names: tuple[Names, Names]) -> list[str]:
    errors = []
    ppu, other = names
    for line, text, on_ppu in _spans(read(path)):
        for match in _ADDR_RE.finditer(text):
            first, last = (int(a, 16) if a else None for a in match.groups())
            if last is not None and path.name == ADDRESS_MAP:
                continue
            want = _suggest(first, last, ppu if on_ppu else other)
            if want:
                errors.append(f"{path}:{line}: address: {match[0]}: use {want}")
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args(argv)
    names = address_names(regs.load_all(), memmap.load(ROOT)[0])
    errors = []
    for arg in args.paths:
        for path in sorted(arg.rglob("*.md")) if arg.is_dir() else [arg]:
            errors += check(path, names)
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
