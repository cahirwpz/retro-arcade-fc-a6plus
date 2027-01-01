"""Check hwref/sources.toml and render its documents in docs/.

Every R-number that a fact cites is a key of that file. hwgen.py writes the page,
checks/evidence.py takes from `kind` what a source can prove, and boards.py
recognizes the dumps by their hash.
"""

from __future__ import annotations

import datetime
import re
import tomllib
from collections.abc import Callable
from pathlib import Path

from vt369lib import doctable, paths, registry

SCHEMA_VERSION = 1
SOURCE = "sources.toml"
ON_DIE_ROM_BYTES = 4096
PARTS = ("flash", "on_die_rom")
PAGE = "references.md"  # lists the documents and emulators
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


def load(root: Path = paths.REPO_ROOT) -> tuple[Sources, list[str]]:
    """Parse root/hwref/sources.toml by number; without the file there are none."""
    path = root / paths.HWREF / SOURCE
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
    path = root / paths.DOCS / registry.DEFAULT_REGISTRY.name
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


def reference_dumps(root: Path = paths.REPO_ROOT) -> Sources:
    """The dumps by number; raise ValueError if the file is invalid."""
    found, errors = load(root)
    dumps, more = _with_consoles(found, root)
    if errors or more:
        raise ValueError("invalid sources:\n  " + "\n  ".join(errors + more))
    return dumps


def _document(ref: str, raw: dict) -> str:
    read = f", read {raw['read']}" if "read" in raw else ""
    return f"**{ref}.** {raw['cite']}{read}.\n{raw.get('note', '')}".rstrip()


def render(root: Path) -> tuple[dict[Path, str], list[str]]:
    """Return {page: text} for the page that lists the documents, and errors."""
    found, errors = load(root)
    if errors or not found:
        return {}, errors
    errors = _with_consoles(found, root)[1]
    page = root / paths.DOCS / PAGE
    if errors or not page.is_file():
        return {}, errors
    documents = [_document(ref, raw) for ref, raw in found.items() if "cite" in raw]
    text, block = page.read_text(encoding="utf-8"), "\n\n".join(documents)
    try:
        text = doctable.replace(
            text, PAGE, f"{paths.HWREF / SOURCE}", "documents", block
        )
    except ValueError as exc:
        return {}, [str(exc)]
    return {page: text}, []
