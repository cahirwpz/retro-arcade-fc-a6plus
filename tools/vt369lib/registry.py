"""Schema, canonical formatting and lookups for docs/consoles.json."""

from __future__ import annotations

import json
import re
from collections.abc import Callable
from pathlib import Path

from vt369lib import opcodes, paths
from vt369lib.levels import LEVELS

DEFAULT_REGISTRY = paths.REPO_ROOT / paths.DOCS / "consoles.json"
SCHEMA_VERSION = 2

VALID_SOCS = frozenset(
    {"vt369", "vt389", "vt36x_unknown", "vt4ffx", "vt42xx", "vt32", "unknown"}
)
VALID_SWAPS = frozenset({*opcodes.SWAPS, "unknown"})
VALID_FLASH_BUS = frozenset({"spi", "parallel", "unknown"})
KNOWN_VT369_INTERNAL_ROMS = frozenset(
    {"vt369_otp", "vt369_std", "vt369_swap_d5_d6", "vt369_spu_other"}
)
VALID_INTERNAL_ROM = KNOWN_VT369_INTERNAL_ROMS | frozenset(
    {"none", "unverified", "unknown"}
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
VALID_EVIDENCE = frozenset(LEVELS) - {"nes"}  # says nothing about a console

ID_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_]*$")


def _one_of(allowed: frozenset[str]) -> tuple[Callable[[object], bool], str]:
    return (
        lambda v: isinstance(v, str) and v in allowed,
        f"expected one of {sorted(allowed)}",
    )


def _is_features(value: object) -> bool:
    return (
        isinstance(value, list)
        and all(isinstance(f, str) and f in VALID_FEATURES for f in value)
        and value == sorted(set(value))
    )


# Console entry key: (predicate, expectation)
CONSOLE_FIELDS: dict[str, tuple[Callable[[object], bool], str]] = {
    "id": (
        lambda v: isinstance(v, str) and bool(ID_PATTERN.fullmatch(v)),
        "expected lowercase letters, digits and underscores",
    ),
    "soc": _one_of(VALID_SOCS),
    "mame_driver": (
        lambda v: isinstance(v, str) and bool(v.strip()),
        "expected a non-empty string",
    ),
    "opcode_swap": _one_of(VALID_SWAPS),
    "flash_bus": _one_of(VALID_FLASH_BUS),
    "flash_mib": (
        lambda v: v is None or (type(v) in (int, float) and v > 0),
        "expected a positive number or null",
    ),
    "sd_slot": (lambda v: isinstance(v, bool), "expected a boolean"),
    # a separate copy-protection chip on the board, of any package
    "protection_ic": (lambda v: isinstance(v, bool), "expected a boolean"),
    "internal_rom": _one_of(VALID_INTERNAL_ROM),
    "features": (_is_features, "expected sorted, unique, valid feature names"),
    "homebrew_deploy": _one_of(VALID_DEPLOY),
    "evidence": _one_of(VALID_EVIDENCE),
    "notes": (lambda v: isinstance(v, str), "expected a string"),
}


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

    ids: list[str] = []
    for idx, entry in enumerate(consoles):
        prefix = f"consoles[{idx}]"
        if not isinstance(entry, dict):
            errors.append(f"{prefix}: entry must be an object")
            continue
        cid = entry.get("id")
        if isinstance(cid, str):
            prefix = f"consoles[{cid}]"
            if cid in ids:
                errors.append(f"{prefix}: duplicate id")
            ids.append(cid)
        if missing := sorted(CONSOLE_FIELDS.keys() - entry.keys()):
            errors.append(f"{prefix}: missing keys {missing}")
        if extra := sorted(entry.keys() - CONSOLE_FIELDS.keys()):
            errors.append(f"{prefix}: unexpected keys {extra}")
        for key, (is_valid, expected) in CONSOLE_FIELDS.items():
            if key in entry and not is_valid(entry[key]):
                errors.append(f"{prefix}: invalid {key} {entry[key]!r}: {expected}")

    if ids != sorted(ids):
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


def load_valid_registry(path: Path) -> dict:
    doc = load_registry(path)
    if errors := validate_registry(doc):
        raise ValueError(f"invalid registry {path}: {errors[0]}")
    return doc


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
