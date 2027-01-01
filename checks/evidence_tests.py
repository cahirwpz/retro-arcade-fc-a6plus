"""Tests for evidence.py."""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import evidence as ev

from vt369lib import registry
from vt369lib.registry_tests import sample_entry, sample_registry

PROOFS = {"observed": ("R29",), "dump": ("R16", "R19"), "emulator": ("R14",)}
KNOWN = {"R3": "", "R14": "emulator", "R16": "dump", "R19": "dump", "R29": "observed"}
PAGES = {
    "references.md": "**R1.** a\n\n**R3.** b\n\n**R14.** c\n",
    "runs.md": "| Ref |\n| --- |\n| R27 | x |\n",
}


def write_pages(root: Path) -> None:
    """Write small source tables, as the evidence check reads them."""
    (root / "docs").mkdir(exist_ok=True)
    for name, text in PAGES.items():
        (root / "docs" / name).write_text(text, encoding="utf-8")
    dumps = [
        {"ref": ref, "part": part, "sha1": ref[1:].rjust(40, "0")}
        for ref, part in (("R16", "flash"), ("R19", "on_die_rom"))
    ]
    doc = sample_registry([sample_entry(dumps=dumps)])
    path = root / "docs/consoles.json"
    path.write_text(registry.format_registry(doc), encoding="utf-8")


def claim(level: str, **kwargs: str) -> ev.Claim:
    return ev.Claim(level, PROOFS.get(level, ()), **kwargs)


class LevelTests(unittest.TestCase):
    def test_order_matches_the_documented_table(self) -> None:
        page = (ev.REPO_ROOT / "docs/references.md").read_text(encoding="utf-8")
        rows = [
            line.split("`")[1] for line in page.splitlines() if line.startswith("| `")
        ]
        self.assertEqual(rows, list(reversed(ev.LEVELS)))

    def test_each_level_needs_its_proof(self) -> None:
        for level in ev.LEVELS:
            with self.subTest(level=level):
                self.assertEqual(ev.check_proof({"X": claim(level)}, KNOWN), [])
                bare = ev.check_proof({"X": ev.Claim(level)}, KNOWN)
                self.assertEqual(bool(bare), level in PROOFS)

    def test_proof_of_another_level_does_not_count(self) -> None:
        for level, proof in (("observed", "R16"), ("dump", "R14"), ("emulator", "R3")):
            with self.subTest(level=level, proof=proof):
                errors = ev.check_proof({"X": ev.Claim(level, (proof,))}, KNOWN)
                self.assertIn("must cite", errors[0])
        both = ev.Claim("observed", ("R16", "R29"))
        self.assertEqual(ev.check_proof({"X": both}, KNOWN), [])

    def test_sources_must_be_listed(self) -> None:
        errors = ev.check_proof({"X": ev.Claim("dump", ("R16", "R99"))}, KNOWN)
        self.assertEqual(errors, ["X: proof cites unknown source R99"])

    def test_sources_come_from_the_docs(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            self.assertEqual(ev.sources(Path(td)), {})
            write_pages(Path(td))
            want = {"R1": "emulator", "R3": "", "R14": "emulator"}
            want |= {"R16": "dump", "R19": "dump", "R27": "observed"}
            self.assertEqual(ev.sources(Path(td)), want)

    def test_repo_sources_use_each_number_once(self) -> None:
        text = "".join(
            (ev.REPO_ROOT / "docs" / name).read_text(encoding="utf-8")
            for name in (*PAGES, "dumps.md")
        )
        refs = [*ev._SOURCE_RE.findall(text), *ev._ROW_RE.findall(text)]
        self.assertEqual(len(refs), len(set(refs)))

    def test_text_may_not_admit_a_guess(self) -> None:
        for word in ("unconfirmed", "candidate"):
            text = f"volume ({word})"
            self.assertTrue(ev.check_proof({"X": claim("dump", desc=text)}, KNOWN))
            self.assertEqual(
                ev.check_proof({"X": claim("unconfirmed", desc=text)}, KNOWN), []
            )

    def test_compare_allows_upgrades_and_explained_downgrades(self) -> None:
        old = {"X": claim("dump"), "Y": claim("dump", downgrade="old reason")}
        self.assertEqual(ev.compare(old, {"X": claim("observed")}), [])
        self.assertEqual(ev.compare(old, {"NEW": claim("unconfirmed")}), [])
        self.assertIn(
            "fell from 'dump' to 'nes'", ev.compare(old, {"X": claim("nes")})[0]
        )
        self.assertEqual(
            ev.compare(old, {"X": claim("nes", downgrade="misread the code")}), []
        )
        # An earlier reason does not cover a second fall.
        stale = {"Y": claim("nes", downgrade="old reason")}
        self.assertTrue(ev.compare(old, stale))


class GitTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        (self.root / "hwref/regs").mkdir(parents=True)
        write_pages(self.root)
        self.git("init", "-q")

    def git(self, *args: str) -> None:
        who = ("-c", "user.name=t", "-c", "user.email=t@example.invalid")
        subprocess.run(
            ["git", "-C", str(self.root), *who, *args],
            check=True,
            capture_output=True,
            env=ev.git_env(),
        )

    def write(self, reg: str, bit: str = "", version: int = 2) -> None:
        text = (
            f'schema_version = {version}\nmodule = "demo"\n[reg.DEMO]\naddr = 0x4100\n'
            f'access = "W"\ndesc = "d"\n{reg}\n'
            f'fields = [{{ mask = 1, name = "DEMO_BIT", desc = "b"{bit} }}]\n'
        )
        (self.root / "hwref/regs/demo.toml").write_text(text, encoding="utf-8")

    def commit(self) -> None:
        self.git("add", "-A")
        self.git("commit", "-q", "--no-verify", "-m", "x")

    def errors(self, base: str | None = None) -> list[str]:
        return ev.check(self.root, base)

    SEEN = 'evidence = "observed"\nproof = ["R27"]'
    DUMP = 'evidence = "dump"\nproof = ["R16"]'

    def test_falling_labels_fail_until_explained(self) -> None:
        self.write(self.SEEN)
        self.assertEqual(self.errors(), [])  # nothing committed yet
        self.commit()
        self.write(self.DUMP)
        found = self.errors()
        self.assertEqual(len(found), 2)  # the bit inherits the fall
        self.assertIn("fell from 'observed' to 'dump'", found[0])
        self.write(self.DUMP + '\ndowngrade = "never ran on the console"')
        self.assertEqual(self.errors(), [])

    def test_a_weaker_bit_is_a_fall_too(self) -> None:
        self.write(self.SEEN)
        self.commit()
        self.write(self.SEEN, ', evidence = "unconfirmed"')
        self.assertIn("DEMO.DEMO_BIT: evidence fell", self.errors()[0])

    def test_spu_instructions_are_claims_too(self) -> None:
        def write_op(claim: str) -> None:
            text = (
                f"schema_version = 2\n[op.spu_x]\nopcode = 2\nmode = 'imp'\n{claim}\n"
            )
            path = self.root / "hwref/spu_isa.toml"
            path.write_text(text + 'desc = "d"\n', encoding="utf-8")

        self.write(self.SEEN)
        write_op('evidence = "dump"')
        self.assertIn("instruction spu_x: evidence 'dump' must cite", self.errors()[0])
        write_op(self.SEEN)
        self.commit()
        write_op(self.DUMP)
        self.assertIn("instruction spu_x: evidence fell", self.errors()[0])

    def test_rising_labels_need_only_proof(self) -> None:
        self.write(self.DUMP)
        self.commit()
        self.write(self.SEEN)
        self.assertEqual(self.errors(), [])
        self.write('evidence = "observed"')
        self.assertIn("must cite", self.errors()[0])

    def test_bits_may_not_outrank_their_register(self) -> None:
        self.write(self.DUMP, ', evidence = "observed", proof = ["R27"]')
        self.assertIn("stronger than DEMO's", self.errors()[0])

    def test_older_schema_is_no_baseline(self) -> None:
        self.write(self.SEEN, version=1)
        self.commit()
        self.write(self.DUMP)
        self.assertEqual(self.errors(), [])

    def test_ignores_the_git_environment_of_a_hook(self) -> None:
        other = self.root / "other-index"
        with mock.patch.dict(os.environ, {"GIT_INDEX_FILE": str(other)}):
            self.write(self.SEEN)
            self.commit()
            self.assertFalse(other.exists())
            self.write(self.DUMP)
            self.assertTrue(self.errors())

    def test_named_base_must_exist(self) -> None:
        self.write(self.SEEN)
        self.commit()
        self.assertEqual(self.errors("HEAD"), [])
        self.assertIn("cannot read Git revision", self.errors("nope")[0])


if __name__ == "__main__":
    unittest.main()
