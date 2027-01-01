#!/usr/bin/env python3
"""Read-only VT369 multi-board analysis and safe copy-based ROM injection."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

from vt369lib import boards, disasm, fat, firmware, ines, opcodes, sdcard


def number(text: str) -> int:
    return int(text, 0)


def rom_info(header: bytes, size: int) -> dict:
    rom = ines.parse(header, size)
    return {
        "header": rom.header.hex(),
        "mapper": rom.mapper,
        "prg_bytes": rom.prg_bytes,
        "chr_bytes": rom.chr_bytes,
        "bytes": rom.size,
    }


def inspect_card(path: Path, start_lba: int | None, short_path: str | None) -> dict:
    with fat.open_regular(path) as stream:
        volume = fat.Volume(stream, start_lba)
        result = asdict(volume.g)
        if short_path:
            entry = volume.lookup(short_path)
            offset, contiguous = volume.extent(entry)
            result["file"] = {
                "path": short_path,
                "offset": f"{offset:#x}",
                "bytes": entry.size,
                "contiguous": contiguous,
            }
            if contiguous and entry.size >= ines.HEADER_BYTES:
                header = fat.read_at(stream, offset, ines.HEADER_BYTES)
                try:
                    result["file"]["ines"] = rom_info(header, entry.size)
                except ValueError as exc:
                    result["file"]["ines_error"] = str(exc)
        return result


def parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("boards", help="list supported board profiles")
    board_choices = list(boards.known_boards())
    for name in ("flash", "lcd", "rom"):
        cmd = sub.add_parser(name)
        cmd.add_argument("image", type=Path)
        if name in ("flash", "lcd"):
            cmd.add_argument(
                "--board",
                choices=board_choices,
                help="target board profile (default: auto-detect by SHA-1)",
            )
        if name == "lcd":
            cmd.add_argument(
                "--offset",
                type=number,
                action="append",
                help="file offset, repeatable; defaults to board reference tables",
            )
    card = sub.add_parser("card")
    card.add_argument("image", type=Path)
    card.add_argument("--start-lba", type=number)
    card.add_argument("--path", help="optional FAT 8.3 file path")
    inj = sub.add_parser("inject")
    inj.add_argument("image", type=Path)
    inj.add_argument("--path", required=True, help="FAT 8.3 target path")
    inj.add_argument("--rom", type=Path, required=True)
    inj.add_argument(
        "--output", type=Path, required=True, help="new regular image, must not exist"
    )
    inj.add_argument("--start-lba", type=number)
    inj.add_argument(
        "--expect-offset", type=number, help="optional byte offset cross-check"
    )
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
    gms = sub.add_parser("games")
    gms.add_argument("image", type=Path, help="private flash dump image")
    gms.add_argument(
        "--board",
        choices=board_choices,
        help="target board profile (default: auto-detect by SHA-1)",
    )
    gms.add_argument(
        "--offset",
        type=number,
        help="menu bank file offset (defaults to board reference offset)",
    )
    gms.add_argument(
        "--format",
        choices=("json", "tsv"),
        default="json",
        help="output format (default json)",
    )
    gms.add_argument(
        "--output", type=Path, help="write report to file instead of stdout"
    )
    gms.add_argument(
        "--force", action="store_true", help="overwrite existing output file"
    )
    gms.add_argument(
        "--allow-unknown",
        action="store_true",
        help="allow decoding a dump that does not match the reference SHA-1",
    )
    return p


def _resolve_profile(ident: dict, board_arg: str | None) -> boards.BoardProfile | None:
    if board_arg is not None:
        return boards.get_board(board_arg)
    if ident["board"] is not None:
        return boards.get_board(ident["board"])
    return None


def board_info(profile: boards.BoardProfile) -> dict:
    menu = disasm.label_offsets(profile.id, firmware.MENU_GAME_BANK)
    lcd = disasm.label_offsets(profile.id, *firmware.LCD_TABLES)
    return {
        "id": profile.id,
        "flash_bytes": profile.flash_bytes,
        "flash_sha1": profile.flash_sha1,
        "lcd_offsets": [f"{o:#x}" for o in lcd],
        "menu_bank_offset": f"{menu[0]:#x}" if menu else None,
    }


def run(args: argparse.Namespace) -> dict:
    if args.command == "boards":
        return {"boards": [board_info(b) for b in boards.known_boards().values()]}
    if args.command == "flash":
        return firmware.identify(fat.read_regular(args.image), board=args.board)
    if args.command == "lcd":
        data = fat.read_regular(args.image)
        ident = firmware.identify(data, board=args.board)
        profile = _resolve_profile(ident, args.board)
        if args.offset is None:
            if not ident["matches_reference"] or profile is None:
                raise ValueError(
                    "unknown flash fingerprint; specify validated --offset values"
                )
            offsets = disasm.label_offsets(profile.id, *firmware.LCD_TABLES)
            if not offsets:
                raise ValueError(
                    f"board '{profile.id}' has no default LCD offsets; specify --offset"
                )
        else:
            offsets = args.offset
        return {
            "tables": [
                {"offset": f"{o:#x}", "commands": firmware.decode(data, o)}
                for o in offsets
            ]
        }
    if args.command == "rom":
        with fat.open_regular(args.image) as stream:
            size = fat.regular_size(stream)
            return rom_info(fat.read_at(stream, 0, ines.HEADER_BYTES), size)
    if args.command == "card":
        return inspect_card(args.image, args.start_lba, args.path)
    if args.command == "disasm":
        return run_disasm(args)
    if args.command == "games":
        return run_games(args)
    return sdcard.inject(
        args.image, args.path, args.rom, args.output, args.start_lba, args.expect_offset
    )


def run_games(args: argparse.Namespace) -> dict | str:
    data = fat.read_regular(args.image)
    ident = firmware.identify(data, board=args.board)
    profile = _resolve_profile(ident, args.board)
    if not args.allow_unknown and not ident["matches_reference"]:
        raise ValueError("unknown flash fingerprint; pass --allow-unknown to decode")
    table_offset = args.offset
    if table_offset is None:
        # --allow-unknown without a board tries the layout of the default board.
        bid = profile.id if profile is not None else boards.DEFAULT_BOARD
        offsets = disasm.label_offsets(bid, firmware.MENU_GAME_BANK)
        if not offsets:
            raise ValueError(
                f"board '{bid}' has no default menu offset; specify --offset"
            )
        table_offset = offsets[0]
    games = firmware.decode_games(data, table_offset=table_offset)
    payload = (
        firmware.format_games_tsv(games)
        if args.format == "tsv"
        else json.dumps({"count": len(games), "games": games}, indent=2) + "\n"
    )
    if args.output is not None:
        fat.write_text(args.output, payload, force=args.force)
        return {
            "count": len(games),
            "format": args.format,
            "output": str(args.output),
        }
    if args.format == "tsv":
        return payload
    return {"count": len(games), "games": games}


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
        result = run(args)
        exit_code = 0
        if args.command == "disasm":
            result, exit_code = result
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
