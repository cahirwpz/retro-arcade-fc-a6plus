#!/usr/bin/env python3
"""Maintain and validate the VT369/VT36x hardware console registry.

Subcommands:
  validate  Check docs/consoles.json against the schema and canonical formatting,
            and the table in docs/dumps.md against it.
  generate  Write the table in docs/dumps.md from docs/consoles.json.
  scan      Fingerprint local read-only dumps in roms/<id>/ and optionally update
            docs/consoles.json.
  summary   Summarize registered consoles by SoC, deployment method, or evidence.
  regs      Survey hardware register writes, bit masks, register tuples, write
            order or unlisted registers across local ROM dumps.
"""

from __future__ import annotations

import argparse
import functools
import json
import re
import sys
from collections.abc import Iterable
from pathlib import Path

from vt369lib import boards, regdb, regscan
from vt369lib.opcodes import SWAPS, swap_opcode
from vt369lib.registry import (
    DEFAULT_REGISTRY,
    KNOWN_VT369_INTERNAL_ROMS,
    VALID_SOCS,
    format_registry,
    load_registry,
    load_valid_registry,
    lookup_opcode_swap,
    render_dumps,
    validate_registry,
)

INTERNAL_ROM_NAMES = frozenset({"internal.bin", "vt369_mask.bin"})
NON_FLASH_SUFFIXES = frozenset({".img", ".chd", ".zip", ".7z", ".json", ".txt", ".md"})
AUX_FILENAMES = frozenset({"serial-rom.bin", "mystery chip.bin", "t24c04a.bin"})

WRITE_OPS = (0x8D, 0x8E, 0x8C)
LOAD_IMM_FOR_WRITE = ((0x8D, 0xA9), (0x8E, 0xA2), (0x8C, 0xA0))
RW_OPS = (0x8D, 0x8E, 0x8C, 0xAD, 0xAE, 0xAC, 0x2C)
SPU_21XX_ADDRS = (
    tuple(range(0x2100, 0x2110))
    + tuple(range(0x2112, 0x211A))
    + tuple(range(0x2120, 0x2124))
    + tuple(range(0x2128, 0x2130))
)


BLOCK_VIEWS = ("masks", "tuples", "sequence", "unlisted")


@functools.cache
def _reg_db() -> regdb.RegDatabase:
    """Load hwref/regs/*.toml on first use, so registry commands do not depend on it."""
    return regdb.load_all()


def _addrs_by_names(*names: str) -> tuple[int, ...]:
    return tuple(_reg_db().by_name[name].addr for name in names)


def _mod_addrs(module: str, *, lo: int = 0, hi: int = 0xFFFF) -> tuple[int, ...]:
    return tuple(
        r.addr for r in _reg_db().modules_by_name[module].regs if lo <= r.addr <= hi
    )


def _lda_sta_re(lda_imm: int, sta_abs: int, name: str) -> re.Pattern[bytes]:
    addr = _reg_db().by_name[name].addr
    return re.compile(
        bytes([lda_imm]) + b"." + bytes([sta_abs, addr & 0xFF, addr >> 8]),
        re.S,
    )


def _find_abs_hits(
    data: bytes, addrs: tuple[int, ...], ops: bytes
) -> list[tuple[int, int]]:
    by_hi: dict[int, set[int]] = {}
    for addr in addrs:
        by_hi.setdefault(addr >> 8, set()).add(addr & 0xFF)
    op_cls = b"[" + re.escape(ops) + b"]"
    alts = [
        b"[" + re.escape(bytes(sorted(los))) + b"]" + re.escape(bytes([hi]))
        for hi, los in sorted(by_hi.items())
    ]
    pat = re.compile(op_cls + b"(?:" + b"|".join(alts) + b")")
    return [
        (m.start(), m.group(0)[1] | (m.group(0)[2] << 8)) for m in pat.finditer(data)
    ]


def _count_clusters(
    hits: list[tuple[int, int]],
    window: int,
    min_distinct: int,
    required: frozenset[int] | None = None,
) -> int:
    clusters = 0
    idx = 0
    total = len(hits)
    while idx < total:
        start_off = hits[idx][0]
        end = idx
        seen: set[int] = set()
        while end < total and hits[end][0] - start_off <= window:
            seen.add(hits[end][1])
            end += 1
        if len(seen) >= min_distinct and (required is None or bool(required & seen)):
            clusters += 1
            idx = end
        else:
            idx += 1
    return clusters


def classify_internal_rom(data: bytes) -> str:
    """Classify a 4 KiB VT369 on-die mask ROM dump via boards.identify_on_die_rom."""
    if len(data) != boards.ON_DIE_ROM_BYTES:
        raise ValueError(
            f"expected {boards.ON_DIE_ROM_BYTES}-byte internal ROM, "
            f"got {len(data)} bytes"
        )
    return boards.identify_on_die_rom(data) or "unknown"


def fingerprint_rom(data: bytes, opcode_swap: str = "none") -> list[str]:
    """Detect VT369/VT4FFX hardware register clusters in a firmware ROM image."""
    w_ops = bytes(swap_opcode(op, opcode_swap) for op in WRITE_OPS)
    rw_ops = bytes(swap_opcode(op, opcode_swap) for op in RW_OPS)
    spu_rw = bytes(RW_OPS)
    lda_imm = swap_opcode(0xA9, opcode_swap)
    sta_abs = swap_opcode(0x8D, opcode_swap)

    groups = regdb.reg_groups(_reg_db())
    features: set[str] = set()
    cluster_specs: tuple[
        tuple[str, tuple[int, ...], bytes, int, int, frozenset[int] | None], ...
    ] = (
        ("onebus", _mod_addrs("vt_banking", lo=0x4100, hi=0x410B), w_ops, 96, 4, None),
        (
            "vt369_base",
            _addrs_by_names(
                "VT_BASE_LO", "VT_BASE_HI", "VT_SPU_CTRL", "VT_SYS_4165", "VT_ROM_CRYPT"
            ),
            rw_ops,
            96,
            2,
            frozenset(_addrs_by_names("VT_BASE_LO", "VT_BASE_HI", "VT_SPU_CTRL")),
        ),
        ("spu_code", tuple(range(0x2800, 0x2834)), spu_rw, 128, 4, None),
        ("spu_code", SPU_21XX_ADDRS, spu_rw, 128, 4, None),
        (
            "alu",
            _mod_addrs("vt_alu", lo=0x4130, hi=0x4137),
            rw_ops,
            64,
            4,
            frozenset(_addrs_by_names("VT_ALU_MUL_HI", "VT_ALU_DIV_HI")),
        ),
        (
            "vram_dma",
            _addrs_by_names("VT_DMA_SRC_LO", "VT_DMA_CTRL", "OAMDMA", "VT_DMA_EXT"),
            w_ops,
            48,
            2,
            frozenset(_addrs_by_names("VT_DMA_SRC_LO", "VT_DMA_CTRL")),
        ),
        (
            "ext_video",
            _mod_addrs("vt_video", lo=0x2010, hi=0x201E),
            w_ops,
            96,
            4,
            frozenset(_addrs_by_names("VT_PPU_MODE1", "VT_EXT_VID0")),
        ),
        (
            "ext_video",
            (*groups["lcdc"][0], 0x204A, _reg_db().by_name["VT_NT_FORMAT"].addr),
            w_ops,
            96,
            3,
            None,
        ),
        ("sdhc", tuple(range(0x4330, 0x4348)), rw_ops, 128, 4, None),
        ("uart", groups["uart"][0], rw_ops, 64, 3, None),
        ("lcdc", tuple(range(0x41B0, 0x41BB)), w_ops, 96, 3, None),
        ("vt4ffx_lcd", tuple(range(0x4FF0, 0x5000)), w_ops, 96, 3, None),
    )

    for feat, addrs, ops, window, min_distinct, required in cluster_specs:
        if feat in features:
            continue
        hits = _find_abs_hits(data, addrs, ops)
        if _count_clusters(hits, window, min_distinct, required) > 0:
            features.add(feat)

    if _lda_sta_re(lda_imm, sta_abs, "VT_SPU_CTRL").search(data):
        features.add("spu_ctrl")
    if _lda_sta_re(lda_imm, sta_abs, "VT_CPU_CTRL").search(data):
        features.add("cpu5m")

    return sorted(features)


def find_dump_files(board_dir: Path) -> tuple[Path | None, Path | None]:
    """Locate the main flash ROM and optional 4 KiB internal ROM in a board folder."""
    if not board_dir.is_dir():
        raise ValueError(f"not a directory: {board_dir}")
    internal: Path | None = None
    candidates: list[Path] = []
    for entry in sorted(board_dir.iterdir()):
        if not entry.is_file() or entry.is_symlink():
            continue
        lname = entry.name.lower()
        size = entry.stat().st_size
        if lname in INTERNAL_ROM_NAMES and size == 4096:
            internal = entry
            continue
        if lname in AUX_FILENAMES or entry.suffix.lower() in NON_FLASH_SUFFIXES:
            continue
        if size >= 65536:
            candidates.append(entry)
    main_rom = max(candidates, key=lambda p: p.stat().st_size) if candidates else None
    return main_rom, internal


def _bytes_to_mib(size: int) -> int | float:
    mib = size / (1024 * 1024)
    if mib.is_integer():
        return int(mib)
    return round(mib, 3)


def scan_board_dir(board_dir: Path, opcode_swap: str = "none") -> dict:
    """Inspect a local board dump directory without modifying any files."""
    main_rom, internal_rom = find_dump_files(board_dir)
    if main_rom is None and internal_rom is None:
        raise ValueError(f"no ROM files found in {board_dir}")
    result: dict = {"id": board_dir.name}
    if main_rom is not None:
        data = main_rom.read_bytes()
        result["flash_mib"] = _bytes_to_mib(len(data))
        result["features"] = fingerprint_rom(data, opcode_swap)
    else:
        result["features"] = []
    if internal_rom is not None:
        result["internal_rom"] = classify_internal_rom(internal_rom.read_bytes())
    return result


def infer_soc(current_soc: str, features: list[str], internal_rom: str) -> str:
    """Refine a console's SoC classification using evidence from its dump."""
    feat_set = set(features)
    vt369_proof = internal_rom in KNOWN_VT369_INTERNAL_ROMS or bool(
        feat_set & {"spu_ctrl", "spu_code", "vt369_base"}
    )
    if vt369_proof:
        if current_soc == "vt389":
            return "vt389"
        return "vt369"
    if (
        "vt4ffx_lcd" in feat_set
        and not (feat_set & {"onebus", "vram_dma", "spu_ctrl", "spu_code"})
        and current_soc in ("unknown", "vt36x_unknown", "vt4ffx")
    ):
        return "vt4ffx"
    return current_soc


def survey_registers(
    data: bytes,
    regs: tuple[int, ...],
    *,
    opcode_swap: str = "none",
    context_regs: tuple[int, ...] | None = None,
    window: int = 48,
    bus: str = "cpu",
) -> dict[str, dict[str, dict]]:
    """Summarize clustered writes (immediate values or 'dyn') to target registers."""
    if not regs:
        raise ValueError("at least one register address is required")
    ctx_set = set(context_regs if context_regs is not None else regs) | set(regs)
    w_ops = bytes(swap_opcode(op, opcode_swap) for op in WRITE_OPS)
    op_to_load = {
        swap_opcode(st, opcode_swap): swap_opcode(ld, opcode_swap)
        for st, ld in LOAD_IMM_FOR_WRITE
    }
    all_hits = _find_abs_hits(data, tuple(sorted(ctx_set)), w_ops)
    target_set = set(regs)

    # Filter hits to those with at least one other distinct register in +/- window.
    by_reg: dict[int, dict[str, dict]] = {r: {} for r in regs}
    total = len(all_hits)
    left = 0
    right = 0
    for off, addr in all_hits:
        if addr not in target_set:
            continue
        while left < total and all_hits[left][0] < off - window:
            left += 1
        while right < total and all_hits[right][0] <= off + window:
            right += 1
        has_peer = any(all_hits[j][1] != addr for j in range(left, right))
        if len(ctx_set) > 1 and not has_peer:
            continue
        st_op = data[off]
        ld_op = op_to_load[st_op]
        imm_val: int | None = None
        if off >= 2 and data[off - 2] == ld_op:
            imm_val = data[off - 1]
            val_key = f"${imm_val:02X}"
        else:
            val_key = "dyn"
        bucket = by_reg[addr].get(val_key)
        if bucket is None:
            entry: dict[str, object] = {"count": 1, "first_offset": f"{off:#x}"}
            if imm_val is not None:
                decoded = regdb.decode_value(_reg_db(), bus, addr, imm_val)
                if decoded is not None:
                    entry["decoded"] = decoded
            by_reg[addr][val_key] = entry
        else:
            bucket["count"] += 1

    result: dict[str, dict[str, dict]] = {}
    for addr in regs:
        entries = by_reg[addr]
        if entries:
            result[f"${addr:04X}"] = dict(
                sorted(entries.items(), key=lambda kv: (-kv[1]["count"], kv[0]))
            )
    return result


def _io_pages(bus: str) -> tuple[tuple[int, int], ...]:
    """256-byte pages that hold registers in hwref/regs/, minus PRG ROM overlaps."""
    pages = {
        reg.addr >> 8
        for mod in _reg_db().modules
        if mod.bus == bus and mod.emit_regs_inc
        for reg in mod.regs
    }
    return tuple((page << 8, page << 8 | 0xFF) for page in sorted(pages))


def _tally(hits: Iterable[tuple[str, int]], limit: int) -> dict[str, dict]:
    """Count hit texts and keep the lowest offset of each, most frequent first."""
    seen: dict[str, dict] = {}
    for text, off in hits:
        entry = seen.setdefault(text, {"count": 0, "first_offset": f"{off:#x}"})
        entry["count"] += 1
    ranked = sorted(seen.items(), key=lambda kv: (-kv[1]["count"], kv[0]))
    return dict(ranked[:limit])


def _label(addr: int, bus: str) -> str:
    reg = _reg_db().by_bus_addr.get((bus, addr))
    return reg.name if reg is not None else f"${addr:04X}"


def survey_blocks(
    data: bytes,
    view: str,
    *,
    regs: tuple[int, ...] = (),
    swaps: Iterable[str] = ("none",),
    bus: str = "cpu",
    limit: int = 20,
) -> dict[str, dict]:
    """Summarize straight-line code blocks for one of BLOCK_VIEWS.

    masks: read-modify-write masks and polled bits per register.
    tuples: final value of each requested register written in one block.
    sequence: requested registers in access order, repeats included.
    unlisted: registers missing from hwref/regs/ next to at least two listed ones.
    """
    if view not in BLOCK_VIEWS:
        raise ValueError(f"unknown view {view!r}; known: {', '.join(BLOCK_VIEWS)}")
    if view != "unlisted" and not regs:
        raise ValueError("at least one register address is required")
    ranges = _io_pages(bus)
    if view != "unlisted":
        ranges = tuple((a, a) for a in sorted(set(regs)))
    blocks = regscan.scan_blocks(
        data,
        ranges,
        swaps=swaps,
        spu=bus == "spu",
        min_distinct={"masks": 1, "unlisted": 3}.get(view, 2),
    )
    if view in ("masks", "unlisted"):
        listed = {addr for b, addr in _reg_db().by_bus_addr if b == bus}
        hits: dict[int, list[tuple[str, int]]] = {}
        for block in blocks:
            if view == "unlisted" and len(block.addrs() & listed) < 2:
                continue
            for acc in block.accesses:
                if acc.kind in "MP" if view == "masks" else acc.addr not in listed:
                    hits.setdefault(acc.addr, []).append((acc.text(), acc.offset))
        return {f"${a:04X}": _tally(hits[a], limit) for a in sorted(hits)}

    rows: dict[str, list[tuple[str, int]]] = {}
    for block in blocks:
        writes = [a for a in block.accesses if a.kind in "WM"]
        if view == "tuples":
            last = {a.addr: a.text() for a in writes}
            pairs = sorted(last.items())
        else:
            pairs = [(a.addr, a.text()) for a in writes]
        if len({addr for addr, _ in pairs}) < 2:
            continue
        text = " ".join(f"{_label(a, bus)}={v}" for a, v in pairs)
        rows.setdefault(block.encoding, []).append((text, block.offset))
    return {enc: _tally(hits, limit) for enc, hits in sorted(rows.items())}


def cmd_validate(args: argparse.Namespace) -> int:
    doc = load_registry(args.registry)
    errors = validate_registry(doc)
    if not errors and args.registry.read_text(encoding="utf-8") != format_registry(doc):
        errors.append(
            f"{args.registry} is not canonically formatted (2-space indent, sorted)"
        )
    page = args.registry.parent / "dumps.md"
    if not errors and page.is_file():
        text = page.read_text(encoding="utf-8")
        if render_dumps(args.registry, text) != text:
            errors.append(
                f"stale table: {page} (run: python3 tools/consoles.py generate)"
            )
    if errors:
        for err in errors:
            print(f"consoles: {err}", file=sys.stderr)
        return 1
    print(f"OK: {len(doc['consoles'])} consoles validated in {args.registry}")
    return 0


def cmd_generate(args: argparse.Namespace) -> int:
    page = args.registry.parent / "dumps.md"
    text = render_dumps(args.registry, page.read_text(encoding="utf-8"))
    page.write_text(text, encoding="utf-8")
    print(f"OK: wrote the table in {page}")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    doc = load_valid_registry(args.registry)

    by_id = {entry["id"]: entry for entry in doc["consoles"]}
    if args.id:
        dirs = [args.roms_dir / args.id]
    else:
        if not args.roms_dir.is_dir():
            raise ValueError(f"not a directory: {args.roms_dir}")
        dirs = sorted(p for p in args.roms_dir.iterdir() if p.is_dir())

    reports: list[dict] = []
    for board_dir in dirs:
        cid = board_dir.name
        entry = by_id.get(cid)
        if entry is None and not args.add:
            continue
        swap = entry["opcode_swap"] if entry is not None else "none"
        # An unknown swap still allows matching SPU code, which is never swapped.
        swap = "none" if swap == "unknown" else swap
        scan = scan_board_dir(board_dir, opcode_swap=swap)
        reports.append(scan)
        if not args.update:
            continue
        if entry is None:
            int_rom = scan.get("internal_rom", "unknown")
            soc = infer_soc("unknown", scan["features"], int_rom)
            entry = {
                "id": cid,
                "soc": soc,
                "mame_driver": "unknown",
                "opcode_swap": "none",
                "flash_bus": "unknown",
                "flash_mib": scan.get("flash_mib"),
                "sd_slot": "sdhc" in scan["features"],
                "protection_ic": False,
                "internal_rom": int_rom,
                "features": scan["features"],
                "homebrew_deploy": "sd_card"
                if "sdhc" in scan["features"]
                else "unknown",
                "evidence": "dump",
                "notes": "",
            }
            doc["consoles"].append(entry)
            by_id[cid] = entry
        else:
            if "flash_mib" in scan:
                entry["flash_mib"] = scan["flash_mib"]
            if "internal_rom" in scan:
                entry["internal_rom"] = scan["internal_rom"]
            entry["features"] = scan["features"]
            entry["soc"] = infer_soc(
                entry["soc"], entry["features"], entry["internal_rom"]
            )
            if entry["evidence"] != "observed":  # a console run outranks a dump
                entry["evidence"] = "dump"

    if args.update:
        post_errors = validate_registry(doc)
        if post_errors:
            raise ValueError(f"refusing to write invalid registry: {post_errors[0]}")
        args.registry.write_text(format_registry(doc), encoding="utf-8")

    print(json.dumps({"scanned": len(reports), "boards": reports}, indent=2))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    doc = load_valid_registry(args.registry)
    consoles = doc["consoles"]
    if args.soc:
        consoles = [c for c in consoles if c["soc"] == args.soc]
    if args.sd_only:
        consoles = [c for c in consoles if c["sd_slot"]]
    if args.dumped_only:
        consoles = [c for c in consoles if c["evidence"] in ("dump", "observed")]

    by_soc: dict[str, int] = {}
    by_deploy: dict[str, int] = {}
    by_evidence: dict[str, int] = {}
    for c in consoles:
        by_soc[c["soc"]] = by_soc.get(c["soc"], 0) + 1
        by_deploy[c["homebrew_deploy"]] = by_deploy.get(c["homebrew_deploy"], 0) + 1
        by_evidence[c["evidence"]] = by_evidence.get(c["evidence"], 0) + 1

    payload = {
        "total": len(consoles),
        "by_soc": dict(sorted(by_soc.items())),
        "by_deploy": dict(sorted(by_deploy.items())),
        "by_evidence": dict(sorted(by_evidence.items())),
        "ids": [c["id"] for c in consoles],
    }
    if args.format == "json":
        print(json.dumps(payload, indent=2))
        return 0
    print(f"Total: {payload['total']}")
    print("By SoC: " + ", ".join(f"{k}={v}" for k, v in payload["by_soc"].items()))
    print(
        "By deploy: " + ", ".join(f"{k}={v}" for k, v in payload["by_deploy"].items())
    )
    print(
        "By evidence: "
        + ", ".join(f"{k}={v}" for k, v in payload["by_evidence"].items())
    )
    if args.soc or args.sd_only or args.dumped_only:
        print("IDs: " + ", ".join(payload["ids"]))
    return 0


def cmd_regs(args: argparse.Namespace) -> int:
    if args.group is not None and args.reg:
        raise ValueError("specify either --group or --reg, not both")
    if args.reg:
        parsed = [regdb.parse_reg_spec(_reg_db(), r) for r in args.reg]
        named_buses = {b for _, b in parsed if b is not None}
        if len(named_buses) > 1:
            raise ValueError("cannot mix CPU and SPU register names in one query")
        regs = tuple(addr for addr, _ in parsed)
        ctx_regs = regs
        is_spu = args.spu or (named_buses == {"spu"})
        label = "custom"
    else:
        label = args.group or "video"
        groups = regdb.reg_groups(_reg_db())
        if label not in groups:
            known = ", ".join(sorted(groups))
            raise ValueError(f"unknown register group {label!r}; known: {known}")
        regs, ctx_regs, is_spu = groups[label]
    if args.spu:
        is_spu = True

    doc = load_valid_registry(args.registry)
    by_id = {entry["id"]: entry for entry in doc["consoles"]}

    targets: list[tuple[str, Path, str]] = []
    if args.target.is_file():
        cid, reg_swap = lookup_opcode_swap(
            console_id=args.id,
            image_path=args.target,
            registry_path=args.registry,
        )
        swap = args.swap if args.swap is not None else reg_swap
        targets.append((cid or args.target.stem, args.target, swap))
    elif args.target.is_dir():
        if args.id:
            dirs = [args.target / args.id]
        else:
            dirs = sorted(p for p in args.target.iterdir() if p.is_dir())
        for board_dir in dirs:
            cid = board_dir.name
            entry = by_id.get(cid)
            if entry is None and not args.id:
                continue
            main_rom, _ = find_dump_files(board_dir)
            if main_rom is None:
                continue
            reg_swap = entry["opcode_swap"] if entry is not None else "none"
            swap = args.swap if args.swap is not None else reg_swap
            targets.append((cid, main_rom, swap))
    else:
        raise ValueError(f"path not found: {args.target}")

    boards_out: list[dict] = []
    for cid, rom_path, swap in targets:
        eff_swap = "none" if is_spu else swap
        if not is_spu and eff_swap == "unknown":
            boards_out.append({"id": cid, "opcode_swap": "unknown", "skipped": True})
            continue
        if not is_spu:
            swap_opcode(0, eff_swap)
        data = rom_path.read_bytes()
        if args.view != "values":
            # Swapped boards also run plain code (VT_ROM_CRYPT), so scan both.
            boards_out.append(
                {
                    "id": cid,
                    "opcode_swap": eff_swap,
                    "spu": is_spu,
                    args.view: survey_blocks(
                        data,
                        args.view,
                        regs=regs,
                        swaps=(eff_swap, "none"),
                        bus="spu" if is_spu else "cpu",
                        limit=args.limit,
                    ),
                }
            )
            continue
        hits = survey_registers(
            data,
            regs,
            opcode_swap=eff_swap,
            context_regs=ctx_regs,
            window=args.window,
            bus="spu" if is_spu else "cpu",
        )
        boards_out.append(
            {
                "id": cid,
                "opcode_swap": eff_swap,
                "spu": is_spu,
                "registers": hits,
            }
        )

    print(json.dumps({"group": label, "boards": boards_out}, indent=2))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="command", required=True)

    val = sub.add_parser("validate", help="validate registry schema and formatting")
    val.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)

    gen = sub.add_parser("generate", help="write the table in dumps.md")
    gen.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)

    sc = sub.add_parser("scan", help="fingerprint local ROM dumps under roms/<id>/")
    sc.add_argument("roms_dir", type=Path, help="directory containing <id>/ subfolders")
    sc.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    sc.add_argument("--id", help="scan only one console id subfolder")
    sc.add_argument(
        "--update", action="store_true", help="write the results back to registry"
    )
    sc.add_argument(
        "--add",
        action="store_true",
        help="with --update, insert unknown subfolders as new console entries",
    )

    sm = sub.add_parser("summary", help="summarize consoles in the registry")
    sm.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    sm.add_argument("--soc", choices=sorted(VALID_SOCS))
    sm.add_argument("--sd-only", action="store_true")
    sm.add_argument(
        "--dumped-only", action="store_true", help="only consoles with a local dump"
    )
    sm.add_argument("--format", choices=("text", "json"), default="text")

    rg = sub.add_parser(
        "regs", help="survey clustered hardware register writes across ROM dumps"
    )
    rg.add_argument(
        "target",
        type=Path,
        help="roms/ directory containing <id>/ folders or a ROM file",
    )
    rg.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    rg.add_argument(
        "--id", help="restrict to one console id (or set id for a single file)"
    )
    rg.add_argument(
        "--group", help="register group in hwref/regs/*.toml (default video)"
    )
    rg.add_argument(
        "--reg",
        action="append",
        help="custom register name or address (e.g. VT_EXT_VID1, $201D, 0x201D)",
    )
    rg.add_argument(
        "--spu",
        action="store_true",
        help="scan unswapped SPU code instead of main-CPU opcode swap",
    )
    rg.add_argument(
        "--swap",
        choices=sorted(SWAPS),
        help="override opcode_swap from consoles.json",
    )
    rg.add_argument(
        "--view",
        choices=("values", *BLOCK_VIEWS),
        default="values",
        help="values: clustered writes (default); masks: RMW masks and polled bits; "
        "tuples: registers set together; sequence: write order; "
        "unlisted: registers missing from hwref/regs/ (ignores --group and --reg)",
    )
    rg.add_argument(
        "--limit", type=int, default=20, help="rows per table in block views"
    )
    rg.add_argument(
        "--window",
        type=int,
        default=48,
        help="cluster window in bytes (default 48)",
    )

    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        if args.command == "validate":
            return cmd_validate(args)
        if args.command == "generate":
            return cmd_generate(args)
        if args.command == "scan":
            return cmd_scan(args)
        if args.command == "regs":
            return cmd_regs(args)
        return cmd_summary(args)
    except (OSError, ValueError) as exc:
        print(f"consoles: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
