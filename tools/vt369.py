#!/usr/bin/env python3
"""Disassemble VT369 firmware dumps with the maps in disasm/."""

import argparse
import json
import sys
from pathlib import Path

from vt369lib import boards, disasm, fat, opcodes


def number(text: str) -> int:
    return int(text, 0)


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    board_choices = list(boards.known_boards())
    dis = sub.add_parser("disasm")
    dis.add_argument(
        "image", type=Path, nargs="?", help="private flash or on-die ROM dump"
    )
    dis.add_argument(
        "--board",
        choices=board_choices,
        help="board map set (default: auto-detect by SHA-1, or a6plus for --list)",
    )
    dis.add_argument(
        "--console",
        help="console id in consoles.json for opcode_swap (default: parent dir)",
    )
    dis.add_argument(
        "--swap",
        choices=sorted(opcodes.SWAPS),
        help="override CPU opcode bit-swap (default: auto from docs/consoles.json)",
    )
    dis.add_argument(
        "--cpu",
        choices=("6502", disasm.SPU_CPU),
        help="CPU mode for ad-hoc --offset disassembly (default 6502)",
    )
    dis.add_argument("--list", action="store_true", help="list mapped segments")
    dis.add_argument("--segment", help="single mapped segment name to disassemble")
    dis.add_argument("--all", action="store_true", help="disassemble all segments")
    dis.add_argument(
        "--offset", type=number, help="file offset for ad-hoc unmapped disassembly"
    )
    dis.add_argument(
        "--size", type=number, help="byte count for ad-hoc unmapped disassembly"
    )
    dis.add_argument(
        "--start-addr",
        type=number,
        help="6502 CPU start address for ad-hoc unmapped disassembly",
    )
    dis.add_argument(
        "--output",
        type=Path,
        help="output file path for --segment or --offset (default stdout)",
    )
    dis.add_argument(
        "--output-dir", type=Path, help="output directory for --all or --segment"
    )
    dis.add_argument(
        "--force", action="store_true", help="overwrite existing output files"
    )
    dis.add_argument(
        "--allow-unknown",
        action="store_true",
        help="allow disassembling a dump that does not match the reference SHA-1",
    )
    dis.add_argument(
        "--lint",
        action="store_true",
        help="check rendered listings for mid-instruction labels and inline data",
    )
    dis.add_argument(
        "--strict",
        action="store_true",
        help="with --lint, fail on warnings as well as errors",
    )
    return p


def _check_disasm_args(args: argparse.Namespace) -> bool:
    """Refuse inconsistent flags; return True for an ad-hoc range."""
    given = [v is not None for v in (args.offset, args.size, args.start_addr)]
    if any(given) and not all(given):
        raise ValueError("--offset, --size, and --start-addr must be set together")
    if any(given) and (args.segment or args.all):
        raise ValueError("cannot combine --offset/--size with --segment or --all")
    if any(given) and (args.output_dir is not None or args.lint):
        raise ValueError(
            "--output-dir and --lint are not supported with ad-hoc --offset"
        )
    if not any(given) and args.cpu is not None:
        raise ValueError("--cpu is only supported with ad-hoc --offset disassembly")
    if not any(given) and bool(args.segment) == bool(args.all):
        raise ValueError(
            "specify exactly one of --segment, --all, or --offset/--size/--start-addr"
        )
    if args.all and args.output is not None:
        raise ValueError("use --output-dir (not --output) with --all")
    if args.output is not None and args.output_dir is not None:
        raise ValueError("specify at most one of --output or --output-dir")
    if args.all and args.output_dir is None and not args.lint:
        raise ValueError("--output-dir is required with --all (unless --lint)")
    return any(given)


def run_disasm(args: argparse.Namespace) -> tuple[dict | str, int]:
    if args.strict and not args.lint:
        raise ValueError("--strict requires --lint")
    if args.list:
        board = args.board or boards.DEFAULT_BOARD
        segments = [seg.to_dict() for seg in disasm.list_segments(board=board)]
        return {"board": board, "segments": segments}, 0
    if args.image is None:
        raise ValueError("image path required unless --list is specified")
    adhoc = _check_disasm_args(args)
    dis = disasm.Disassembler(
        args.image,
        board=args.board,
        console=args.console,
        swap=args.swap,
        allow_unknown=args.allow_unknown,
    )
    if adhoc:
        cpu = args.cpu or "6502"
        segments = [disasm.range_segment(args.offset, args.size, args.start_addr, cpu)]
    else:
        segments = dis.select(None if args.all else [args.segment])

    dests = [
        args.output_dir / f"{seg.name}.s" if args.output_dir else args.output
        for seg in segments
    ]
    for dst in dests:
        if dst is not None and dst.exists() and not args.force:
            raise ValueError(f"output already exists: {dst} (use --force)")

    reports, failed = [], False
    for seg, dst in zip(segments, dests, strict=True):
        listing = dis.listing(seg)
        if dst is None and not args.lint:
            return listing, 0
        report: dict = {"segment": seg.name}
        if adhoc:
            report = {
                "offset": f"{args.offset:#x}",
                "size": f"{args.size:#x}",
                "start_addr": f"${args.start_addr:04x}",
            }
        if dst is not None:
            fat.write_text(dst, listing, force=args.force)
            report |= {"output": str(dst), "bytes": len(listing.encode("utf-8"))}
        if args.lint:
            report |= disasm.lint_listing(listing, seg)
            failed |= bool(report["errors"] or (args.strict and report["warnings"]))
        reports.append(report)
    if args.output is not None:
        return reports[0], int(failed)
    return {"written" if args.output_dir else "lint": reports}, int(failed)


def main(argv: list[str] | None = None) -> int:
    args = parser().parse_args(argv)
    try:
        result, exit_code = run_disasm(args)
        if isinstance(result, str):
            print(result, end="")
        else:
            print(json.dumps(result, indent=2))
    except (OSError, ValueError) as exc:
        print(f"vt369: {exc}", file=sys.stderr)
        return 1
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
