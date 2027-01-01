"""Check hwref/sources.toml and render the lists of sources in docs/.

Every R-number that a fact cites is a key of that file. hwgen.py writes the pages,
checks/evidence.py takes from `kind` what a source can prove, and boards.py
recognizes the dumps by their hash.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from collections.abc import Callable
from pathlib import Path

from vt369lib import REPO_ROOT, doctable, registry

SCHEMA_VERSION = 1
SOURCE = "sources.toml"
ON_DIE_ROM_BYTES = 4096
PARTS = {"flash": "Flash", "on_die_rom": "On-die ROM"}  # wording in docs/dumps.md
# Page in docs/: key of its generated block
PAGES = {"references.md": "documents", "dumps.md": "dumps", "runs.md": "runs"}
_REF_RE = re.compile(r"R[1-9]\d*")

Check = tuple[Callable[[object], bool], str]
_TEXT: Check = (lambda v: isinstance(v, str) and bool(v.strip()), "text")
_DATE: Check = (lambda v: type(v) is datetime.date, "a date")
_SHA1: Check = (
    lambda v: isinstance(v, str) and bool(re.fullmatch(r"[0-9a-f]{40}", v)),
    "40 lowercase hex digits",
)
_PART: Check = (lambda v: v in PARTS, f"one of {', '.join(PARTS)}")
_DOCUMENT: dict[str, Check] = {"cite": _TEXT, "read": _DATE, "note": _TEXT}
# Kind of source: its keys
KINDS: dict[str, dict[str, Check]] = {
    "document": _DOCUMENT,
    "emulator": _DOCUMENT,
    "dump": {"console": _TEXT, "part": _PART, "sha1": _SHA1},
    "run": {"date": _DATE, "program": _TEXT, "shows": _TEXT},
}
OPTIONAL = frozenset({"read", "note"})

Sources = dict[str, dict]


def _check(ref: str, raw: object) -> list[str]:
    """Report what is wrong with one source."""
    if not _REF_RE.fullmatch(ref):
        return [f"{SOURCE}: unexpected key {ref!r}"]
    kind = raw.get("kind") if isinstance(raw, dict) else None
    if kind not in KINDS:
        return [f"{SOURCE}: {ref}: kind must be one of {', '.join(KINDS)}"]
    keys = KINDS[kind]
    extra = sorted(raw.keys() - keys - {"kind"})
    missing = sorted(keys - raw.keys() - OPTIONAL)
    return [
        *(f"{SOURCE}: {ref}: unexpected key {key!r}" for key in extra),
        *(f"{SOURCE}: {ref}: missing {key}" for key in missing),
        *(
            f"{SOURCE}: {ref}: {key} must be {wanted}"
            for key, (is_valid, wanted) in keys.items()
            if key in raw and not is_valid(raw[key])
        ),
    ]


def load(root: Path = REPO_ROOT) -> tuple[Sources, list[str]]:
    """Parse root/hwref/sources.toml by number; without the file there are none."""
    path = root / "hwref" / SOURCE
    if not path.is_file():
        return {}, []
    try:
        doc = tomllib.loads(path.read_text(encoding="utf-8"))
    except tomllib.TOMLDecodeError as exc:
        return {}, [f"{SOURCE}: failed to parse TOML: {exc}"]
    errors = []
    if doc.pop("schema_version", None) != SCHEMA_VERSION:
        errors.append(f"{SOURCE}: schema_version must be {SCHEMA_VERSION}")
    good = {}
    hashes: dict[str, str] = {}
    for ref, raw in doc.items():
        problems = _check(ref, raw)
        if not problems and raw["kind"] == "dump":
            first = hashes.setdefault(raw["sha1"], ref)
            if first != ref:
                problems = [f"{SOURCE}: {ref}: same sha1 as {first}"]
        errors += problems
        if not problems:
            good[ref] = raw
    return dict(sorted(good.items(), key=lambda item: int(item[0][1:]))), errors


def _with_consoles(found: Sources, root: Path) -> tuple[Sources, list[str]]:
    """Dumps with their registry entry as "console", and their size as "bytes"."""
    dumps = {ref: raw for ref, raw in found.items() if raw["kind"] == "dump"}
    if not dumps:
        return {}, []
    path = root / "docs" / registry.DEFAULT_REGISTRY.name
    try:
        consoles = {c["id"]: c for c in registry.load_valid_registry(path)["consoles"]}
    except (OSError, ValueError) as exc:
        return {}, [f"{SOURCE}: dumps need the console registry: {exc}"]
    out, errors = {}, []
    for ref, raw in dumps.items():
        console = consoles.get(raw["console"])
        if console is None:
            errors.append(
                f"{SOURCE}: {ref}: no console {raw['console']!r} in {path.name}"
            )
            continue
        flash = int((console["flash_mib"] or 0) * 1024 * 1024)
        size = flash if raw["part"] == "flash" else ON_DIE_ROM_BYTES
        out[ref] = raw | {"console": console, "bytes": size}
    return out, errors


def reference_dumps(root: Path = REPO_ROOT) -> Sources:
    """The dumps by number; raise ValueError if the file is invalid."""
    found, errors = load(root)
    dumps, more = _with_consoles(found, root)
    if errors or more:
        raise ValueError("invalid sources:\n  " + "\n  ".join(errors + more))
    return dumps


def _document(ref: str, raw: dict) -> str:
    read = f", read {raw['read']}" if "read" in raw else ""
    return f"**{ref}.** {raw['cite']}{read}.\n{raw.get('note', '')}".rstrip()


def _table(title: str, head: str, rows: list[tuple[str, ...]]) -> str:
    columns = head.split(", ")
    table = [columns, ["---"] * len(columns), *rows]
    lines = [f"| {' | '.join(cells)} |" for cells in table]
    return "\n".join([f"**Table 1.** {title}", "", *lines])


def _size(count: int) -> str:
    mib, rest = divmod(count, 1024 * 1024)
    return f"{count // 1024} KiB" if rest else f"{mib} MiB"


def render(root: Path) -> tuple[dict[Path, str], list[str]]:
    """Return {page: text} for the pages that list sources, and errors."""
    found, errors = load(root)
    if errors or not found:
        return {}, errors
    dumps, errors = _with_consoles(found, root)
    dump_rows = [
        (
            *(ref, f"`{d['console']['id']}`", d["console"]["soc"].upper()),
            *(PARTS[d["part"]], _size(d["bytes"]), f"`{d['sha1']}`"),
        )
        for ref, d in dumps.items()
    ]
    runs = {ref: raw for ref, raw in found.items() if raw["kind"] == "run"}
    run_rows = [
        (ref, str(r["date"]), r["program"], r["shows"]) for ref, r in runs.items()
    ]
    blocks = {
        "documents": "\n\n".join(
            _document(ref, raw) for ref, raw in found.items() if "cite" in raw
        ),
        "dumps": _table(
            "Dumps cited as sources", "Ref, Board, SoC, Part, Size, SHA-1", dump_rows
        ),
        "runs": _table(
            "Runs cited as sources", "Ref, Date, Program, What it showed", run_rows
        ),
    }
    outputs = {}
    for name, key in PAGES.items():
        page = root / "docs" / name
        if page.is_file():
            text = page.read_text(encoding="utf-8")
            try:
                outputs[page] = doctable.replace(
                    text, name, f"hwref/{SOURCE}", key, blocks[key]
                )
            except ValueError as exc:
                errors.append(str(exc))
    return outputs, errors
