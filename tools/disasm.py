#!/usr/bin/env python3
"""Disassemble a VT369 dump with da65 and the maps in disasm/.

  disasm.py --board a6plus --list               segments of a board
  disasm.py DUMP --all                          all segments, into build/disasm/
  disasm.py DUMP --segment bank_3f              one segment, to stdout
  disasm.py DUMP --offset 0xe6000 --size 0x2000 --start-addr 0xe000

The SHA-1 of a dump in hwref/sources.toml selects its board; pass --board for others.
da65 reads plain 6502 code only, so this undoes the opcode swap of a board first and
gives da65 stand-ins for the SPU instructions.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from vt369lib import hwdb, opcodes

MAPS = hwdb.ROOT / "disasm"
SPU_CPU = "vt3xx_spu"
PLAIN_CPU = "6502_plain"  # unswapped code on a board with an opcode swap
ADHOC = """\
GLOBAL {{ CPU "{cpu}"; STARTADDR ${start:04X}; INPUTOFFS ${offs:X}; INPUTSIZE ${size:X};
          COMMENTS 4; }};
ASMINC {{ FILE "src/inc/regs/{inc}.inc"; }};
"""
# The vectors at the end of the address space are data.
VECTORS = """\
RANGE {{ START ${start:04X}; END $FFF9; TYPE Code; }};
RANGE {{ START $FFFA; END $FFFF; TYPE AddrTable; }};
"""

_INSN_LINE_RE = re.compile(
    r"^(?P<label>(?:\w+:)?)\s+[a-z]{3}\s*(?P<operand>\S*)\s*; (?P<addr>[0-9A-F]{4}) "
    r"[0-9A-F]{2}(?P<rest>(?: [0-9A-F]{2})*\s+)(?P<text>\S.*)$"
)


@dataclass(frozen=True)
class Segment:
    """What we need from an .info file; da65 parses and checks the rest."""

    name: str
    text: str
    cpu: str
    start: int
    offs: int
    size: int

    def code(self) -> list[tuple[int, int]]:
        """First and last address of each code range."""
        ranges = []
        for body in re.findall(r"^RANGE\s*\{(.*?)\}", self.text, re.M | re.S):
            kind = re.search(r"TYPE\s+(\w+)", body)[1]
            ranges.append((kind.lower(), _number("START", body), _number("END", body)))
        if not ranges:
            return [(self.start, self.start + self.size - 1)]
        return [(lo, hi) for kind, lo, hi in ranges if kind == "code"]


def _number(key: str, text: str) -> int:
    if not (match := re.search(rf"\b{key}\s+\$([0-9A-Fa-f]+)", text)):
        raise ValueError(f"missing {key}")
    return int(match[1], 16)


def parse(name: str, text: str) -> Segment:
    numbers = (_number(k, text) for k in ("STARTADDR", "INPUTOFFS", "INPUTSIZE"))
    return Segment(name, text, re.search(r'\bCPU\s+"(\w+)"', text)[1], *numbers)


def segments(board: str) -> dict[str, Segment]:
    files = sorted((MAPS / board).glob("*.info"))
    if not files:
        raise ValueError(f"no maps in disasm/{board}")
    return {f.stem: parse(f.stem, f.read_text(encoding="utf-8")) for f in files}


def find_da65() -> str:
    local = hwdb.ROOT / ".venv/bin/da65"
    found = str(local) if local.is_file() else shutil.which("da65")
    if not found:
        raise ValueError("da65 not found; run 'source ./activate'")
    return found


def _map_opcodes(
    data: bytes, segment: Segment, decode: Callable[[int], int]
) -> tuple[bytes, dict[int, int]]:
    """Map opcode bytes in code ranges; return the copy and {addr: original}."""
    out = bytearray(data)
    changed: dict[int, int] = {}
    for addr, end in segment.code():
        while addr <= end:
            pos = addr - segment.start
            raw, plain = out[pos], decode(out[pos])
            size = opcodes.length(plain)
            if plain != raw and addr + size - 1 <= end:
                out[pos] = plain
                changed[addr] = raw
            addr += size
    return bytes(out), changed


def _restore_spu_opcodes(listing: str, swapped: dict[int, int]) -> str:
    """Put the SPU opcodes back into a listing of the swapped copy."""
    lines = listing.splitlines()
    left = dict(swapped)
    for i, raw in enumerate(lines):
        match = _INSN_LINE_RE.match(raw)
        if not match or int(match["addr"], 16) not in left:
            continue
        opcode = left.pop(int(match["addr"], 16))
        # The macro name implies the addressing mode, so keep the address only.
        operand = re.sub(r"^a:|^\(|\),y$|,[xy]$", "", match["operand"])
        text = chr(opcode) if 0x20 < opcode < 0x7F else "."
        name = opcodes.spu_opcodes()[opcode][1]
        head = f"{match['label']:<8}{name} {operand}".rstrip()
        lines[i] = (
            f"{head:<48}; {match['addr']} {opcode:02X}{match['rest']}{text}"
            f"{match['text'][1:]}"
        )
    if left:
        raise ValueError(f"da65 did not decode the SPU opcode at ${min(left):04x}")
    return "\n".join(lines) + "\n"


def listing(image: Path, segment: Segment, swap: str) -> str:
    """Render one segment from a temporary copy that da65 can read."""
    data = image.read_bytes()[segment.offs : segment.offs + segment.size]
    if len(data) < segment.size:
        raise ValueError(f"{segment.name}: the dump is too short")
    spu = segment.cpu == SPU_CPU
    swap = "none" if spu or segment.cpu == PLAIN_CPU else swap
    data, changed = _map_opcodes(
        data,
        segment,
        (lambda op: opcodes.spu_opcodes().get(op, (op,))[0])
        if spu
        else (lambda op: opcodes.swap_opcode(op, swap)),
    )
    info = re.sub(r"\bINPUTOFFS\s+\S+;", "INPUTOFFS $0;", segment.text)
    info = re.sub(r'\bCPU\s+"\w+"', 'CPU "6502"', info)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_info, tmp_image = Path(tmp) / f"{segment.name}.info", Path(tmp) / image.name
        tmp_info.write_text(info, encoding="utf-8")
        tmp_image.write_bytes(data)
        cmd = [find_da65(), "-i", tmp_info, tmp_image]
        run = subprocess.run(cmd, cwd=hwdb.ROOT, capture_output=True, text=True)
        if run.returncode or run.stderr:
            raise ValueError(f"da65: {run.stderr.replace(str(tmp_info), segment.name)}")
        text = run.stdout.replace(str(tmp_image), str(image))
    # da65 accepts a label inside an instruction, but it means that a map is wrong.
    for name in re.findall(r'^LABEL\s*\{[^}]*?NAME\s+"(\w+)"', segment.text, re.M):
        if re.search(rf"^{name}\s*:= \* \+", text, re.M):
            raise ValueError(f"{segment.name}: {name} is inside an instruction")
    if spu:
        return _restore_spu_opcodes(text, changed)
    if swap == "none":
        return text
    return f"; Opcode swap: {swap} ({len(changed)} code opcodes unswapped)\n{text}"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )

    def number(text: str) -> int:
        return int(text, 0)

    parser.add_argument("image", type=Path, nargs="?")
    parser.add_argument("--board", help="folder in disasm/; vt369 is the on-die ROM")
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--list", action="store_true")
    what.add_argument("--all", action="store_true")
    what.add_argument("--segment")
    what.add_argument("--offset", type=number, help="with --size and --start-addr")
    parser.add_argument("--size", type=number)
    parser.add_argument("--start-addr", type=number)
    parser.add_argument("--cpu", choices=("6502", SPU_CPU), default="6502")
    parser.add_argument("--swap", choices=opcodes.SWAPS, help="default: of the board")
    parser.add_argument("--output-dir", type=Path, help="default: build/disasm/BOARD")
    args = parser.parse_args(argv)
    try:
        hw = hwdb.load()
        source = hw.identify(args.image.read_bytes()) if args.image else None
        console = source["console"] if source else None
        board = args.board or console
        if not args.board and source and source["part"] == "on_die_rom":
            board = "vt369"
        if args.list:
            for seg in segments(board or "a6plus").values():
                span = f"${seg.start:04X}-${seg.start + seg.size - 1:04X}"
                print(
                    f"{seg.name:<20} {seg.offs:#08x} {seg.size:#07x} {span} {seg.cpu}"
                )
            return 0
        if not args.image:
            raise ValueError("no dump given")
        swap = args.swap or hw.consoles.get(console or board, {}).get("opcode_swap")
        if args.offset is not None:
            start, size = args.start_addr, args.size
            if None in (start, size):
                raise ValueError("--offset needs --size and --start-addr")
            inc = "spu" if args.cpu == SPU_CPU else "cpu_all"
            text = ADHOC.format(
                cpu=args.cpu, start=start, offs=args.offset, size=size, inc=inc
            )
            if args.cpu == "6502" and start + size == 0x10000 and size > 6:
                text += VECTORS.format(start=start)
            print(listing(args.image, parse("range", text), swap or "none"), end="")
            return 0
        if not board:
            raise ValueError("unknown dump; pass --board")
        found = segments(board)
        if args.segment:
            if args.segment not in found:
                raise ValueError(f"no segment {args.segment!r}: {', '.join(found)}")
            found = {args.segment: found[args.segment]}
        for seg in found.values():
            text = listing(args.image, seg, swap or "none")
            if args.segment and not args.output_dir:
                print(text, end="")
                continue
            folder = args.output_dir or hwdb.ROOT / "build/disasm" / board
            folder.mkdir(parents=True, exist_ok=True)
            (folder / f"{seg.name}.s").write_text(text, encoding="utf-8")
            print(f"wrote {folder / seg.name}.s")
        return 0
    except (OSError, ValueError) as exc:
        print(f"disasm: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
