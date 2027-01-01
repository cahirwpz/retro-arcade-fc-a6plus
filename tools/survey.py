#!/usr/bin/env python3
"""Show how the code in a ROM dump uses the registers in hwref/.

  survey.py DUMP                                which register modules it uses
  survey.py DUMP --view values --module vt_video
  survey.py DUMP --view sequence --module vt_dma --reg OAMDMA

Views, each with a count and the offset of the first hit:
  modules   blocks that use a module, and how many of its registers
  values    values written to each register, with the names of their bits
  masks     read-modify-write masks and polled bits of each register
  tuples    values that one block leaves in several registers
  sequence  the same writes in order
  unlisted  registers that hwref/ lacks, next to at least two that it has

A block is straight-line code. The opcode swap comes from hwref/consoles.toml for a
known dump; pass --swap for a new one. Plain code is always surveyed too.
"""

from __future__ import annotations

import argparse
import sys
from collections import defaultdict
from pathlib import Path

from vt369lib import hwdb, regscan

VIEWS = ("modules", "values", "masks", "tuples", "sequence", "unlisted")
MIN_REGS = 3  # registers in one block that make a module or a gap credible

Hits = dict[str, list[tuple[str, int]]]  # row heading: (text, offset) of each hit


def survey(
    hw: hwdb.Hwref,
    data: bytes,
    view: str,
    *,
    bus: str = "cpu",
    regs: set[int] = frozenset(),
    swap: str = "none",
) -> Hits:
    """Collect the hits of one view; regs limits all but modules and unlisted."""
    known = hw.on_bus(bus)
    broad = view in ("modules", "unlisted")
    if broad:
        pages = sorted({addr >> 8 for addr in known})
        ranges = [(page << 8, page << 8 | 0xFF) for page in pages]
    else:
        ranges = [(addr, addr) for addr in sorted(regs or known)]
    least = MIN_REGS if broad else 1 if view == "masks" else min(2, len(ranges))
    # Swapped boards also run plain code (VT_ROM_CRYPT), and SPU code is always plain.
    swaps = ("none",) if bus == "spu" else (swap, "none")
    blocks = regscan.scan_blocks(
        data, ranges, swaps=swaps, spu=bus == "spu", min_distinct=least
    )

    def name(addr: int) -> str:
        return known[addr]["name"] if addr in known else f"${addr:04X}"

    hits: Hits = defaultdict(list)
    for block in blocks:
        writes = [a for a in block.accesses if a.kind in "WM"]
        if view == "modules":
            used = defaultdict(set)
            for addr in block.addrs() & known.keys():
                used[known[addr]["module"]].add(name(addr))
            for module, names in used.items():
                if len(names) >= MIN_REGS:
                    hits[module] += [(n, block.offset) for n in sorted(names)]
        elif view == "values":
            for acc in writes:
                text = acc.text()
                if acc.value is not None and acc.addr in known:
                    bits = hwdb.decode(hw.fields(known[acc.addr]), acc.value)
                    text += f" {bits}" if bits else ""
                hits[name(acc.addr)].append((text, acc.offset))
        elif view == "masks":
            for acc in block.accesses:
                if acc.kind in "MP":
                    hits[name(acc.addr)].append((acc.text(), acc.offset))
        elif view == "unlisted":
            if len(block.addrs() & known.keys()) >= 2:
                for acc in block.accesses:
                    if acc.addr not in known:
                        hits[name(acc.addr)].append((acc.text(), acc.offset))
        else:
            pairs = [(a.addr, a.text()) for a in writes]
            if view == "tuples":
                pairs = sorted(dict(pairs).items())
            if len({addr for addr, _ in pairs}) >= 2:
                text = " ".join(f"{name(addr)}={value}" for addr, value in pairs)
                hits[block.encoding].append((text, block.offset))
    return hits


def tally(hits: list[tuple[str, int]], limit: int) -> list[tuple[int, int, str]]:
    """(count, first offset, text), most frequent first."""
    seen: dict[str, list[int]] = defaultdict(list)
    for text, offset in hits:
        seen[text].append(offset)
    rows = [(len(offsets), offsets[0], text) for text, offsets in seen.items()]
    return sorted(rows, key=lambda row: (-row[0], row[2]))[:limit]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("dump", type=Path)
    parser.add_argument("--view", choices=VIEWS, default="modules")
    parser.add_argument("--module", action="append", default=[], help="repeatable")
    parser.add_argument("--reg", action="append", default=[], help="repeatable")
    parser.add_argument("--spu", action="store_true", help="survey embedded SPU code")
    parser.add_argument("--swap", help="such as d1_d4; default: of the board")
    parser.add_argument("--limit", type=int, default=20, help="rows per heading")
    args = parser.parse_args(argv)
    try:
        hw, data = hwdb.load(), args.dump.read_bytes()
        if unknown := set(args.module) - hw.modules.keys():
            raise ValueError(f"no module {min(unknown)!r}: {', '.join(hw.modules)}")
        wanted = [r for r in hw.regs.values() if r["module"] in args.module]
        wanted += [hwdb.find_reg(hw, text) for text in args.reg]
        buses = {r["bus"] for r in wanted} | ({"spu"} if args.spu else set())
        if len(buses) > 1:
            raise ValueError("cannot mix main-CPU and SPU registers")
        source, swap = hw.identify(data), args.swap
        if source and not swap:
            swap = hw.consoles[source["console"]]["opcode_swap"]
        if not swap:
            print("unknown dump: assuming no opcode swap", file=sys.stderr)
        hits = survey(
            hw,
            data,
            args.view,
            bus=buses.pop() if buses else "cpu",
            regs={r["addr"] for r in wanted},
            swap=swap or "none",
        )
        for heading, found in sorted(hits.items()):
            if args.view == "modules":
                blocks, names = {o for _, o in found}, {n for n, _ in found}
                print(f"{heading:<12} {len(blocks):6} blocks {len(names):4} registers")
                continue
            print(heading)
            for count, offset, text in tally(found, args.limit):
                print(f"{count:6} {offset:#09x} {text}")
        return 0
    except (OSError, ValueError) as exc:
        print(f"survey: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
