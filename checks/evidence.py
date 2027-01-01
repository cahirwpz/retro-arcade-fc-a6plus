#!/usr/bin/env python3
"""Check the evidence labels in hwref/: their proof and how they change.

Usage: evidence.py [--base REV]

Prints one line for each violation and exits 1 if any. A claim is one register, one
of its bit fields, one memory region or one SPU instruction. A violation is a claim that
  - cites no source of its level, or a source that docs/ does not list
  - admits a guess in its text, but has a stronger label than `unconfirmed`
  - is a bit with a stronger label than its register
  - fell below its label in REV (default: HEAD) without a new `downgrade` reason
A claim may grow stronger freely, because its new proof is checked.
tools/vt369lib/levels.py orders the levels; docs/references.md explains them to readers.
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

from vt369lib import REPO_ROOT, memmap, regdb, registry, spuisa
from vt369lib.levels import LEVELS, Claim

Claims = dict[str, Claim]

RANK = {name: rank for rank, name in enumerate(LEVELS)}
NEEDS = {  # what the proof of a level must cite
    "emulator": "an emulator (R1 or R14)",
    "dump": "a dump from docs/consoles.json",
    "observed": "a console run from docs/runs.md",
}
EMULATORS = ("R1", "R14")
# Words that admit a guess, so the label may not claim more.
_GUESS_RE = re.compile(r"\b(?:unconfirmed|candidate)\b", re.IGNORECASE)
_ROW_RE = re.compile(r"^\| (R\d+) \|", re.MULTILINE)
_SOURCE_RE = re.compile(r"^\*\*(R\d+)\.\*\*", re.MULTILINE)


def weaker(a: str, b: str) -> bool:
    """Return True if evidence level a is weaker than b."""
    return RANK[a] < RANK[b]


def sources(root: Path) -> dict[str, str]:
    """Map each numbered source in docs/ to the level it can prove, or to ""."""

    def find(name: str, pattern: re.Pattern[str]) -> list[str]:
        page = root / "docs" / name
        return pattern.findall(page.read_text("utf-8")) if page.is_file() else []

    found = dict.fromkeys(find("references.md", _SOURCE_RE), "")
    found |= {ref: "emulator" for ref in EMULATORS if ref in found}
    consoles = root / "docs" / registry.DEFAULT_REGISTRY.name
    if consoles.is_file():
        dumps = registry.reference_dumps(consoles)
        found |= dict.fromkeys((dump["ref"] for dump in dumps), "dump")
    return found | dict.fromkeys(find("runs.md", _ROW_RE), "observed")


def check_proof(claims: Claims, known: dict[str, str]) -> list[str]:
    """Report claims that cite unknown sources or none that proves their level."""
    errors = []
    for name, claim in claims.items():
        errors += [
            f"{name}: proof cites unknown source {ref}"
            for ref in claim.proof
            if ref not in known
        ]
        needs = NEEDS.get(claim.evidence)
        if needs and claim.evidence not in map(known.get, claim.proof):
            errors.append(f"{name}: evidence {claim.evidence!r} must cite {needs}")
        guess = _GUESS_RE.search(claim.desc)
        if guess and weaker("unconfirmed", claim.evidence):
            errors.append(
                f"{name}: text says {guess[0]!r} but evidence is {claim.evidence!r}"
            )
    return errors


def compare(old: Claims, new: Claims) -> list[str]:
    """Report claims that grew weaker without a new downgrade reason."""
    return [
        f"{name}: evidence fell from {old[name].evidence!r} to {claim.evidence!r}; "
        'say why with downgrade = "..."'
        for name, claim in new.items()
        if name in old
        and weaker(claim.evidence, old[name].evidence)
        and claim.downgrade in ("", old[name].downgrade)
    ]


def git_env() -> dict[str, str]:
    """The environment without GIT_*, which hooks set for another repository."""
    return {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}


def _git(root: Path, *args: str) -> str | None:
    try:
        proc = subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True,
            check=False,
            encoding="utf-8",
            env=git_env(),
        )
    except OSError:
        return None
    return proc.stdout if proc.returncode == 0 else None


def checkout_hwref(root: Path, ref: str, schema_version: int, dest: Path) -> bool:
    """Write the hwref/ of a Git revision below dest; return False without a revision.

    Files with another schema_version are left out: their labels followed other rules.
    """
    names = _git(root, "ls-tree", "-r", "--name-only", ref, "./hwref/")
    if names is None:
        return False
    version = re.compile(rf"^schema_version = {schema_version}$", re.MULTILINE)
    for name in names.split():
        text = _git(root, "show", f"{ref}:./{name}") if name.endswith(".toml") else None
        if text and version.search(text):
            path = dest / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return True


def register_claims(db: regdb.RegDatabase) -> tuple[Claims, list[str]]:
    """Claims of every register and bit field, and labels stronger than the register's.

    A bit without its own label, or with a stronger one, takes the register's label.
    """
    claims: Claims = {}
    errors = []
    for mod in db.modules:
        for reg in mod.regs:
            claims[reg.name] = reg.claim
            shared = [f for k in reg.use_fields for f in mod.shared_fields[k].fields]
            for fld in (*reg.fields, *shared):
                name = f"{reg.name}.{fld.name or fld.mask_name or f'${fld.mask:02X}'}"
                own = fld.claim or Claim(
                    reg.evidence, reg.claim.proof, reg.claim.downgrade, fld.desc
                )
                if weaker(reg.evidence, own.evidence):
                    if fld in reg.fields:
                        errors.append(f"{name}: evidence is stronger than {reg.name}'s")
                    own = Claim(
                        reg.evidence, reg.claim.proof, reg.claim.downgrade, fld.desc
                    )
                claims[name] = own
    return claims, errors


def region_claims(memory: memmap.MemoryMap) -> Claims:
    """Evidence claims of all regions."""
    return {
        f"region {r.name}": Claim(r.evidence, r.proof, r.downgrade, r.desc)
        for r in memory.regions
    }


def instruction_claims(ops: tuple[spuisa.SpuOp, ...]) -> Claims:
    """Evidence claims of all SPU instructions."""
    return {f"instruction {op.name}": op.claim for op in ops}


def load_claims(root: Path) -> tuple[Claims, list[str]]:
    """Read every claim below root/hwref, and what is wrong with reading them."""
    db, errors = regdb.load_all_with_errors(root / regdb.REGS_DIR)
    memory, memory_errors = memmap.load(root)
    ops, op_errors = spuisa.load(root)
    claims, label_errors = register_claims(db)
    claims |= region_claims(memory) | instruction_claims(ops)
    return claims, errors + memory_errors + op_errors + label_errors


def check(root: Path, base: str | None = None) -> list[str]:
    """Check all proofs, and compare the labels with a Git revision (default HEAD)."""
    claims, errors = load_claims(root)
    errors += check_proof(claims, sources(root))
    with tempfile.TemporaryDirectory() as td:
        old = Path(td)
        found = checkout_hwref(root, base or "HEAD", regdb.SCHEMA_VERSION, old)
        if base and not found:
            errors.append(f"cannot read Git revision {base!r}")
        if found and any(old.iterdir()):
            # The old tree lacks disasm/, so only its claims count, not its errors.
            errors += compare(load_claims(old)[0], claims)
    return sorted(set(errors))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base", metavar="REV", help="revision to compare with")
    args = parser.parse_args(argv)
    errors = check(REPO_ROOT, args.base)
    for error in errors:
        print(error, file=sys.stderr)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
