"""Synthetic tests for the console registry schema and lookups."""

import tempfile
import unittest
from pathlib import Path

from vt369lib import doctable, registry


def sample_entry(cid: str = "testboard", **overrides: object) -> dict:
    entry: dict = {
        "id": cid,
        "soc": "vt36x_unknown",
        "mame_driver": "nes_vt369_vtunknown",
        "opcode_swap": "none",
        "flash_bus": "spi",
        "flash_mib": 4,
        "sd_slot": False,
        "protection_ic": False,
        "internal_rom": "unknown",
        "features": [],
        "homebrew_deploy": "spi_flash",
        "evidence": "unconfirmed",
        "notes": "Synthetic test board.",
    }
    entry.update(overrides)
    return entry


def sample_registry(entries: list[dict] | None = None) -> dict:
    return {
        "schema_version": registry.SCHEMA_VERSION,
        "updated": "2026-12-31",
        "sources": ["Synthetic test fixture"],
        "consoles": entries if entries is not None else [sample_entry()],
    }


class RegistryTests(unittest.TestCase):
    def test_valid_registry_passes(self) -> None:
        doc = sample_registry([sample_entry("alpha"), sample_entry("beta")])
        self.assertEqual(registry.validate_registry(doc), [])

    def test_rejects_schema_violations(self) -> None:
        self.assertTrue(registry.validate_registry([]))
        bad_ver = sample_registry()
        bad_ver["schema_version"] = 99
        self.assertTrue(registry.validate_registry(bad_ver))

        unsorted = sample_registry([sample_entry("zeta"), sample_entry("alpha")])
        self.assertTrue(
            any("sorted" in err for err in registry.validate_registry(unsorted))
        )

        dup = sample_registry([sample_entry("dup"), sample_entry("dup")])
        self.assertTrue(
            any("duplicate" in err for err in registry.validate_registry(dup))
        )

        bad_enum = sample_registry(
            [
                sample_entry(
                    "bad",
                    soc="nes",
                    opcode_swap="bad",
                    flash_bus="nand",
                    flash_mib=-1,
                    sd_slot="yes",
                    protection_ic=1,
                    internal_rom="bad",
                    features=["z_fake"],
                    homebrew_deploy="cart",
                    evidence="guess",
                )
            ]
        )
        errs = registry.validate_registry(bad_enum)
        self.assertGreaterEqual(len(errs), 8)

    def test_reports_each_field_problem_once(self) -> None:
        entry = sample_entry("alpha", soc=["vt369"], extra=1)
        del entry["notes"]
        errors = registry.validate_registry(sample_registry([entry]))
        self.assertEqual(len(errors), 3, errors)

    def test_dumps(self) -> None:
        flash = {"ref": "R9", "part": "flash", "sha1": "a" * 40}
        rom = {"ref": "R10", "part": "on_die_rom", "sha1": "b" * 40}
        page = "\n".join(doctable.markers("docs/consoles.json", "dumps"))
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "consoles.json"
            doc = sample_registry([sample_entry(dumps=[rom, flash])])
            path.write_text(registry.format_registry(doc), encoding="utf-8")
            dumps = registry.reference_dumps(path)
            self.assertEqual([d["bytes"] for d in dumps], [4 << 20, 4096])
            text = registry.render_dumps(path, page)
            row = f"| R9 | `testboard` | VT36X_UNKNOWN | Flash | 4 MiB | `{'a' * 40}` |"
            self.assertIn(row, text)
            self.assertEqual(registry.render_dumps(path, text), text)
            with self.assertRaisesRegex(ValueError, "one pair"):
                registry.render_dumps(path, "")
        bad = {
            "invalid dumps": [
                [flash | {"sha1": "A" * 40}],
                [flash | {"part": "sd_card"}],
                [flash | {"ref": "16"}],
                [flash | {"size": 1}],
                ["R9"],
            ],
            "duplicate dump ref": [[flash, rom | {"ref": "R9"}]],
            "duplicate dump sha1": [[flash, rom | {"sha1": "a" * 40}]],
        }
        for want, cases in bad.items():
            for dumps in cases:
                with self.subTest(want=want, dumps=dumps):
                    doc = sample_registry([sample_entry(dumps=dumps)])
                    self.assertIn(want, "\n".join(registry.validate_registry(doc)))

    def test_lookup_opcode_swap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg_path = root / "consoles.json"
            doc = sample_registry(
                [
                    sample_entry("board_swap", opcode_swap="d1_d4"),
                    sample_entry("board_unk", opcode_swap="unknown"),
                ]
            )
            reg_path.write_text(registry.format_registry(doc), encoding="utf-8")
            rom_path = root / "board_swap" / "flash.bin"

            # Auto-lookup by parent dir and explicit console id
            self.assertEqual(
                registry.lookup_opcode_swap(
                    image_path=rom_path, registry_path=reg_path
                ),
                ("board_swap", "d1_d4"),
            )
            self.assertEqual(
                registry.lookup_opcode_swap(
                    console_id="board_unk", registry_path=reg_path
                ),
                ("board_unk", "unknown"),
            )
            with self.assertRaises(ValueError):
                registry.lookup_opcode_swap(
                    console_id="no_such_board", registry_path=reg_path
                )
