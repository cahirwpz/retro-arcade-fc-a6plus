#!/usr/bin/env python3
"""Maintain and validate the VT369/VT36x hardware console registry.

Subcommands:
  validate  Check docs/consoles.json against the schema and canonical formatting.
  scan      Fingerprint local read-only dumps in roms/<id>/ and optionally update
            docs/consoles.json.
  summary   Summarize registered consoles by SoC, deployment method, or evidence.
  regs      Survey clustered hardware register writes across local ROM dumps.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import zlib
from pathlib import Path

DEFAULT_REGISTRY = Path(__file__).resolve().parent.parent / "docs" / "consoles.json"
SCHEMA_VERSION = 1

VALID_SOCS = frozenset(
    {"vt369", "vt389", "vt36x_unknown", "vt4ffx", "vt42xx", "vt32", "unknown"}
)
VALID_SWAPS = frozenset(
    {
        "none",
        "d5_d6",
        "d1_d4",
        "d4_d5",
        "d6_d7",
        "d6_d7_d1_d2",
        "d4_d5_d1_d2",
        "unknown",
    }
)
VALID_FLASH_BUS = frozenset({"spi", "parallel", "unknown"})
VALID_INTERNAL_ROM = frozenset(
    {
        "none",
        "vt369_std",
        "vt369_swap_d5_d6",
        "vt369_sd",
        "vt369_spu_other",
        "unverified",
        "unknown",
    }
)
VALID_FEATURES = frozenset(
    {
        "alu",
        "cpu5m",
        "ext_video",
        "lcdc",
        "onebus",
        "sdhc",
        "spu_code",
        "spu_ctrl",
        "uart",
        "vram_dma",
        "vt369_base",
        "vt4ffx_lcd",
    }
)
VALID_DEPLOY = frozenset({"sd_card", "spi_flash", "parallel_flash", "unknown"})
VALID_EVIDENCE = frozenset({"observed", "strong_inference", "candidate", "unknown"})

REQUIRED_CONSOLE_KEYS = frozenset(
    {
        "id",
        "soc",
        "mame_driver",
        "opcode_swap",
        "flash_bus",
        "flash_mib",
        "sd_slot",
        "protection_ic",
        "internal_rom",
        "features",
        "homebrew_deploy",
        "evidence",
        "notes",
    }
)

ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_]*$")

# Known 4 KiB VT369 on-die mask ROM CRC32 fingerprints (first 2 KiB is the SPU ROM).
VT369_SPU_HALF_CRC32 = 0xA4F9DBEA
INTERNAL_ROM_BY_CRC32 = {
    0xDA5850F0: "vt369_std",
    0x57C9CEA9: "vt369_swap_d5_d6",
    0x0C21E000: "vt369_sd",
}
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
REG_GROUPS: dict[str, tuple[tuple[int, ...], tuple[int, ...], bool]] = {
    # group: (target_regs, context_regs_for_clustering, is_spu)
    "video": (
        (0x2010, 0x201C, 0x201D, 0x201E, 0x2008, 0x2050, 0x2051),
        (
            0x2000,
            0x2001,
            0x2008,
            0x2010,
            0x2018,
            0x201A,
            0x201C,
            0x201D,
            0x201E,
            0x2020,
            0x2022,
            0x2050,
            0x2051,
        ),
        False,
    ),
    "spu": (
        (0x2102, 0x2205, 0x2400, 0x2401, 0x2800, 0x2810),
        (
            0x2100,
            0x2101,
            0x2102,
            0x2103,
            0x2205,
            0x2206,
            0x2400,
            0x2401,
            0x2404,
            0x2800,
            0x2801,
        ),
        True,
    ),
    "dma": (
        (0x4014, 0x4024, 0x4034, 0x412D, 0x4201),
        (0x2003, 0x2006, 0x2008, 0x4014, 0x4024, 0x4034, 0x412D, 0x4200, 0x4201),
        False,
    ),
}


def _swap_bits(byte: int, bit_a: int, bit_b: int) -> int:
    if ((byte >> bit_a) & 1) != ((byte >> bit_b) & 1):
        return byte ^ ((1 << bit_a) | (1 << bit_b))
    return byte


def swap_opcode(byte: int, swap_name: str) -> int:
    """Apply a VT-family CPU opcode bit-swap to a standard 6502 opcode."""
    if swap_name in ("none", "unknown"):
        return byte
    if swap_name == "d5_d6":
        return _swap_bits(byte, 5, 6)
    if swap_name == "d1_d4":
        return _swap_bits(byte, 1, 4)
    if swap_name == "d4_d5":
        return _swap_bits(byte, 4, 5)
    if swap_name == "d6_d7":
        return _swap_bits(byte, 6, 7)
    if swap_name == "d6_d7_d1_d2":
        return _swap_bits(_swap_bits(byte, 6, 7), 1, 2)
    if swap_name == "d4_d5_d1_d2":
        return _swap_bits(_swap_bits(byte, 4, 5), 1, 2)
    raise ValueError(f"unsupported opcode_swap: {swap_name!r}")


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
    """Classify a 4 KiB VT369 on-die mask ROM dump without exposing raw hashes."""
    if len(data) != 4096:
        raise ValueError(f"expected 4096-byte internal ROM, got {len(data)} bytes")
    crc = zlib.crc32(data) & 0xFFFFFFFF
    if crc in INTERNAL_ROM_BY_CRC32:
        return INTERNAL_ROM_BY_CRC32[crc]
    half0_crc = zlib.crc32(data[:2048]) & 0xFFFFFFFF
    if half0_crc == VT369_SPU_HALF_CRC32:
        return "vt369_spu_other"
    return "unknown"


def fingerprint_rom(data: bytes, opcode_swap: str = "none") -> list[str]:
    """Detect VT369/VT4FFX hardware register clusters in a firmware ROM image."""
    w_ops = bytes(swap_opcode(op, opcode_swap) for op in WRITE_OPS)
    rw_ops = bytes(swap_opcode(op, opcode_swap) for op in RW_OPS)
    spu_rw = bytes(RW_OPS)
    lda_imm = swap_opcode(0xA9, opcode_swap)
    sta_abs = swap_opcode(0x8D, opcode_swap)

    features: set[str] = set()
    cluster_specs: tuple[
        tuple[str, tuple[int, ...], bytes, int, int, frozenset[int] | None], ...
    ] = (
        ("onebus", tuple(range(0x4100, 0x410C)), w_ops, 96, 4, None),
        (
            "vt369_base",
            (0x4160, 0x4161, 0x4162, 0x4165, 0x4169),
            rw_ops,
            96,
            2,
            frozenset({0x4160, 0x4161, 0x4162}),
        ),
        ("spu_code", tuple(range(0x2800, 0x2834)), spu_rw, 128, 4, None),
        ("spu_code", SPU_21XX_ADDRS, spu_rw, 128, 4, None),
        (
            "alu",
            tuple(range(0x4130, 0x4138)),
            rw_ops,
            64,
            4,
            frozenset({0x4135, 0x4137}),
        ),
        (
            "vram_dma",
            (0x4024, 0x4034, 0x4014, 0x412D),
            w_ops,
            48,
            2,
            frozenset({0x4024, 0x4034}),
        ),
        (
            "ext_video",
            (
                0x2010,
                0x2011,
                0x2012,
                0x2013,
                0x2014,
                0x2015,
                0x2016,
                0x2017,
                0x2018,
                0x201A,
                0x201C,
                0x201D,
                0x201E,
            ),
            w_ops,
            96,
            4,
            frozenset({0x2010, 0x201C}),
        ),
        (
            "ext_video",
            (
                0x2040,
                0x2041,
                0x2042,
                0x2043,
                0x2044,
                0x2045,
                0x2046,
                0x2047,
                0x2048,
                0x2049,
                0x204A,
                0x2050,
            ),
            w_ops,
            96,
            3,
            None,
        ),
        ("sdhc", tuple(range(0x4330, 0x4348)), rw_ops, 128, 4, None),
        ("uart", (0x4198, 0x4199, 0x419A, 0x419B, 0x419D), rw_ops, 64, 3, None),
        ("lcdc", tuple(range(0x41B0, 0x41BB)), w_ops, 96, 3, None),
        ("vt4ffx_lcd", tuple(range(0x4FF0, 0x5000)), w_ops, 96, 3, None),
    )

    for feat, addrs, ops, window, min_distinct, required in cluster_specs:
        if feat in features:
            continue
        hits = _find_abs_hits(data, addrs, ops)
        if _count_clusters(hits, window, min_distinct, required) > 0:
            features.add(feat)

    # Exact idiom: LDA #imm; STA $4162 (VT_SPU_CTRL)
    pat_spu = re.compile(bytes([lda_imm]) + b"." + bytes([sta_abs, 0x62, 0x41]), re.S)
    if pat_spu.search(data):
        features.add("spu_ctrl")

    # Exact idiom: LDA #imm; STA $411C (VT_CPU_CTRL)
    pat_cpu = re.compile(bytes([lda_imm]) + b"." + bytes([sta_abs, 0x1C, 0x41]), re.S)
    if pat_cpu.search(data):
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
    """Refine a console's SoC classification using observed dump evidence."""
    feat_set = set(features)
    vt369_proof = internal_rom in (
        "vt369_std",
        "vt369_swap_d5_d6",
        "vt369_sd",
        "vt369_spu_other",
    ) or bool(feat_set & {"spu_ctrl", "spu_code", "vt369_base"})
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


def validate_registry(doc: object) -> list[str]:
    """Return a list of schema violations for a parsed consoles.json object."""
    errors: list[str] = []
    if not isinstance(doc, dict):
        return ["root must be a JSON object"]
    if doc.get("schema_version") != SCHEMA_VERSION:
        errors.append(f"schema_version must be {SCHEMA_VERSION}")
    updated = doc.get("updated")
    if not isinstance(updated, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", updated):
        errors.append("updated must be an ISO YYYY-MM-DD date string")
    sources = doc.get("sources")
    if not isinstance(sources, list) or not all(
        isinstance(s, str) and s.strip() for s in sources
    ):
        errors.append("sources must be a list of non-empty strings")
    consoles = doc.get("consoles")
    if not isinstance(consoles, list):
        return [*errors, "consoles must be a list"]

    seen_ids: set[str] = set()
    ids_in_order: list[str] = []
    for idx, entry in enumerate(consoles):
        prefix = f"consoles[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        keys = set(entry.keys())
        missing = sorted(REQUIRED_CONSOLE_KEYS - keys)
        extra = sorted(keys - REQUIRED_CONSOLE_KEYS)
        if missing:
            errors.append(f"{prefix}: missing keys {missing}")
        if extra:
            errors.append(f"{prefix}: unexpected keys {extra}")
        cid = entry.get("id")
        if not isinstance(cid, str) or not ID_PATTERN.fullmatch(cid):
            errors.append(f"{prefix}: invalid id {cid!r}")
        else:
            prefix = f"consoles[{cid}]"
            if cid in seen_ids:
                errors.append(f"{prefix}: duplicate id")
            seen_ids.add(cid)
            ids_in_order.append(cid)
        if entry.get("soc") not in VALID_SOCS:
            errors.append(f"{prefix}: invalid soc {entry.get('soc')!r}")
        mame_drv = entry.get("mame_driver")
        if not isinstance(mame_drv, str) or not mame_drv.strip():
            errors.append(f"{prefix}: mame_driver must be a non-empty string")
        if entry.get("opcode_swap") not in VALID_SWAPS:
            errors.append(f"{prefix}: invalid opcode_swap {entry.get('opcode_swap')!r}")
        if entry.get("flash_bus") not in VALID_FLASH_BUS:
            errors.append(f"{prefix}: invalid flash_bus {entry.get('flash_bus')!r}")
        fmib = entry.get("flash_mib")
        if fmib is not None and (
            isinstance(fmib, bool) or not isinstance(fmib, (int, float)) or fmib <= 0
        ):
            errors.append(f"{prefix}: flash_mib must be positive number or null")
        if not isinstance(entry.get("sd_slot"), bool):
            errors.append(f"{prefix}: sd_slot must be boolean")
        if not isinstance(entry.get("protection_ic"), bool):
            errors.append(f"{prefix}: protection_ic must be boolean")
        if entry.get("internal_rom") not in VALID_INTERNAL_ROM:
            errors.append(
                f"{prefix}: invalid internal_rom {entry.get('internal_rom')!r}"
            )
        feats = entry.get("features")
        if not isinstance(feats, list) or not all(
            isinstance(f, str) and f in VALID_FEATURES for f in feats
        ):
            errors.append(f"{prefix}: features must be a list of valid feature names")
        elif feats != sorted(set(feats)):
            errors.append(f"{prefix}: features must be sorted and unique")
        if entry.get("homebrew_deploy") not in VALID_DEPLOY:
            errors.append(
                f"{prefix}: invalid homebrew_deploy {entry.get('homebrew_deploy')!r}"
            )
        if entry.get("evidence") not in VALID_EVIDENCE:
            errors.append(f"{prefix}: invalid evidence {entry.get('evidence')!r}")
        notes = entry.get("notes")
        if not isinstance(notes, str):
            errors.append(f"{prefix}: notes must be a string")

    if ids_in_order != sorted(ids_in_order):
        errors.append("consoles must be sorted alphabetically by id")
    return errors


def format_registry(doc: dict) -> str:
    """Serialize a registry dict in canonical deterministic JSON."""
    normalized = {
        "schema_version": doc["schema_version"],
        "updated": doc["updated"],
        "sources": doc["sources"],
        "consoles": sorted(doc["consoles"], key=lambda item: item["id"]),
    }
    return json.dumps(normalized, indent=2, ensure_ascii=False) + "\n"


def load_registry(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc


def lookup_opcode_swap(
    console_id: str | None = None,
    image_path: Path | None = None,
    registry_path: Path = DEFAULT_REGISTRY,
) -> tuple[str | None, str]:
    """Resolve (console_id, opcode_swap) from consoles.json by ID or parent dir."""
    if not registry_path.is_file():
        if console_id is not None:
            raise ValueError(f"console registry not found: {registry_path}")
        return None, "none"
    doc = load_registry(registry_path)
    by_id = {entry["id"]: entry for entry in doc.get("consoles", ())}
    if console_id is not None:
        entry = by_id.get(console_id)
        if entry is None:
            raise ValueError(f"unknown console id {console_id!r} in {registry_path}")
        return console_id, entry["opcode_swap"]
    if image_path is not None:
        parent = image_path.resolve().parent.name
        entry = by_id.get(parent)
        if entry is not None:
            return parent, entry["opcode_swap"]
    return None, "none"


def survey_registers(
    data: bytes,
    regs: tuple[int, ...],
    *,
    opcode_swap: str = "none",
    context_regs: tuple[int, ...] | None = None,
    window: int = 48,
) -> dict[str, dict[str, dict]]:
    """Summarize clustered writes (immediate values or 'dyn') to target registers."""
    if not regs:
        raise ValueError("at least one register address is required")
    eff_swap = "none" if opcode_swap in ("none", "unknown") else opcode_swap
    ctx_set = set(context_regs if context_regs is not None else regs) | set(regs)
    w_ops = bytes(swap_opcode(op, eff_swap) for op in WRITE_OPS)
    op_to_load = {
        swap_opcode(st, eff_swap): swap_opcode(ld, eff_swap)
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
        if off >= 2 and data[off - 2] == ld_op:
            val_key = f"${data[off - 1]:02X}"
        else:
            val_key = "dyn"
        bucket = by_reg[addr].get(val_key)
        if bucket is None:
            by_reg[addr][val_key] = {"count": 1, "first_offset": f"{off:#x}"}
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


def cmd_validate(args: argparse.Namespace) -> int:
    raw = args.registry.read_text(encoding="utf-8")
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"consoles: invalid JSON in {args.registry}: {exc}", file=sys.stderr)
        return 1
    errors = validate_registry(doc)
    if not errors and raw != format_registry(doc):
        errors.append(
            f"{args.registry} is not canonically formatted (2-space indent, sorted)"
        )
    if errors:
        for err in errors:
            print(f"consoles: {err}", file=sys.stderr)
        return 1
    print(f"OK: {len(doc['consoles'])} consoles validated in {args.registry}")
    return 0


def cmd_scan(args: argparse.Namespace) -> int:
    doc = load_registry(args.registry)
    errors = validate_registry(doc)
    if errors:
        raise ValueError(f"invalid registry {args.registry}: {errors[0]}")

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
                "evidence": "observed",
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
            entry["evidence"] = "observed"

    if args.update:
        post_errors = validate_registry(doc)
        if post_errors:
            raise ValueError(f"refusing to write invalid registry: {post_errors[0]}")
        args.registry.write_text(format_registry(doc), encoding="utf-8")

    print(json.dumps({"scanned": len(reports), "boards": reports}, indent=2))
    return 0


def cmd_summary(args: argparse.Namespace) -> int:
    doc = load_registry(args.registry)
    errors = validate_registry(doc)
    if errors:
        raise ValueError(f"invalid registry {args.registry}: {errors[0]}")
    consoles = doc["consoles"]
    if args.soc:
        consoles = [c for c in consoles if c["soc"] == args.soc]
    if args.sd_only:
        consoles = [c for c in consoles if c["sd_slot"]]
    if args.observed_only:
        consoles = [c for c in consoles if c["evidence"] == "observed"]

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
    if args.soc or args.sd_only or args.observed_only:
        print("IDs: " + ", ".join(payload["ids"]))
    return 0


def _parse_reg_addr(text: str) -> int:
    s = text.strip()
    val = int(s[1:], 16) if s.startswith("$") else int(s, 0)
    if not 0 <= val <= 0xFFFF:
        raise ValueError(f"register address out of 16-bit range: {text!r}")
    return val


def cmd_regs(args: argparse.Namespace) -> int:
    if args.group is not None and args.reg:
        raise ValueError("specify either --group or --reg, not both")
    if args.group is not None:
        regs, ctx_regs, is_spu = REG_GROUPS[args.group]
        label = args.group
    elif args.reg:
        regs = tuple(_parse_reg_addr(r) for r in args.reg)
        ctx_regs = regs
        is_spu = args.spu
        label = "custom"
    else:
        regs, ctx_regs, is_spu = REG_GROUPS["video"]
        label = "video"
    if args.spu:
        is_spu = True

    doc = load_registry(args.registry)
    errors = validate_registry(doc)
    if errors:
        raise ValueError(f"invalid registry {args.registry}: {errors[0]}")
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
        hits = survey_registers(
            data,
            regs,
            opcode_swap=eff_swap,
            context_regs=ctx_regs,
            window=args.window,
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

    sc = sub.add_parser("scan", help="fingerprint local ROM dumps under roms/<id>/")
    sc.add_argument("roms_dir", type=Path, help="directory containing <id>/ subfolders")
    sc.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    sc.add_argument("--id", help="scan only one console id subfolder")
    sc.add_argument(
        "--update", action="store_true", help="write observed results back to registry"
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
    sm.add_argument("--observed-only", action="store_true")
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
    rg.add_argument("--group", choices=sorted(REG_GROUPS), help="named register group")
    rg.add_argument(
        "--reg", action="append", help="custom register address ($201D or 0x201D)"
    )
    rg.add_argument(
        "--spu",
        action="store_true",
        help="scan unswapped SPU code instead of main-CPU opcode swap",
    )
    rg.add_argument(
        "--swap",
        choices=sorted(s for s in VALID_SWAPS if s != "unknown"),
        help="override opcode_swap from consoles.json",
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
