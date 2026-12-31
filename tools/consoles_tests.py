"""Synthetic unit tests for tools/consoles.py."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parent))
import consoles


def _emit_abs(op: int, addr: int, swap: str = "none") -> bytes:
    return bytes((consoles.swap_opcode(op, swap), addr & 0xFF, (addr >> 8) & 0xFF))


def _emit_lda_sta(val: int, addr: int, swap: str = "none") -> bytes:
    return bytes((consoles.swap_opcode(0xA9, swap), val)) + _emit_abs(0x8D, addr, swap)


def _sample_entry(cid: str = "testboard", **overrides: object) -> dict:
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
        "evidence": "candidate",
        "notes": "Synthetic test board.",
    }
    entry.update(overrides)
    return entry


def _sample_registry(entries: list[dict] | None = None) -> dict:
    return {
        "schema_version": consoles.SCHEMA_VERSION,
        "updated": "2026-12-31",
        "sources": ["Synthetic test fixture"],
        "consoles": entries if entries is not None else [_sample_entry()],
    }


class SwapOpcodeTests(unittest.TestCase):
    def test_swaps_are_involutions(self) -> None:
        for swap in (
            "none",
            "d5_d6",
            "d1_d4",
            "d4_d5",
            "d6_d7",
            "d6_d7_d1_d2",
            "d4_d5_d1_d2",
        ):
            for op in (0x20, 0x2C, 0x8D, 0xA9, 0xAD, 0xEA):
                swapped = consoles.swap_opcode(op, swap)
                self.assertEqual(consoles.swap_opcode(swapped, swap), op)

    def test_known_bit_swaps(self) -> None:
        self.assertEqual(consoles.swap_opcode(0xA9, "d5_d6"), 0xC9)
        self.assertEqual(consoles.swap_opcode(0x8D, "d6_d7_d1_d2"), 0x4B)
        self.assertEqual(consoles.swap_opcode(0xA9, "d6_d7_d1_d2"), 0x69)

    def test_rejects_unknown_swap(self) -> None:
        with self.assertRaises(ValueError):
            consoles.swap_opcode(0x8D, "bogus_swap")


class InternalRomTests(unittest.TestCase):
    def test_rejects_wrong_size(self) -> None:
        with self.assertRaises(ValueError):
            consoles.classify_internal_rom(b"\x00" * 2048)

    def test_unknown_4kib_rom(self) -> None:
        self.assertEqual(consoles.classify_internal_rom(b"\x55" * 4096), "unknown")

    def test_delegates_to_boards_on_die_classifier(self) -> None:
        buf = bytes(range(256)) * 16
        with mock.patch.object(
            consoles.boards, "identify_on_die_rom", return_value="vt369_std"
        ):
            self.assertEqual(consoles.classify_internal_rom(buf), "vt369_std")
        with mock.patch.object(
            consoles.boards, "identify_on_die_rom", return_value="vt369_spu_other"
        ):
            self.assertEqual(consoles.classify_internal_rom(buf), "vt369_spu_other")


class FingerprintTests(unittest.TestCase):
    def test_detects_vt369_features_unswapped(self) -> None:
        rom = bytearray(b"\xff" * 65536)
        code = b"".join(
            [
                _emit_abs(0x8D, 0x4100),
                _emit_abs(0x8D, 0x4105),
                _emit_abs(0x8D, 0x4107),
                _emit_abs(0x8D, 0x410B),
                _emit_abs(0x8D, 0x4160),
                _emit_abs(0x8D, 0x4161),
                _emit_lda_sta(0x0D, 0x4162),
                _emit_lda_sta(0xA0, 0x411C),
                _emit_abs(0x8D, 0x4130),
                _emit_abs(0x8D, 0x4131),
                _emit_abs(0x8D, 0x4134),
                _emit_abs(0x8D, 0x4135),
                _emit_abs(0x8D, 0x4034),
                _emit_abs(0x8D, 0x4024),
                _emit_abs(0x8D, 0x2010),
                _emit_abs(0x8D, 0x2011),
                _emit_abs(0x8D, 0x201C),
                _emit_abs(0x8D, 0x201E),
                _emit_abs(0x8D, 0x4330),
                _emit_abs(0x8D, 0x4331),
                _emit_abs(0x8D, 0x4334),
                _emit_abs(0xAD, 0x4340),
                _emit_abs(0x8D, 0x4198),
                _emit_abs(0x8D, 0x419A),
                _emit_abs(0x8D, 0x419D),
                _emit_abs(0x8D, 0x41B0),
                _emit_abs(0x8D, 0x41B3),
                _emit_abs(0x8D, 0x41BA),
                # Unswapped SPU DSP block
                _emit_abs(0x8D, 0x2800),
                _emit_abs(0x8D, 0x2801),
                _emit_abs(0x8D, 0x2810),
                _emit_abs(0x8D, 0x2820),
            ]
        )
        rom[0x1000 : 0x1000 + len(code)] = code
        feats = consoles.fingerprint_rom(bytes(rom), "none")
        self.assertEqual(
            feats,
            [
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
            ],
        )

    def test_detects_swapped_cpu_and_unswapped_spu(self) -> None:
        swap = "d5_d6"
        code = b"".join(
            [
                _emit_lda_sta(0x0D, 0x4162, swap),
                _emit_abs(0x8D, 0x4034, swap),
                _emit_abs(0x8D, 0x4024, swap),
                # SPU code is always unswapped
                _emit_abs(0x8D, 0x2100, "none"),
                _emit_abs(0x8D, 0x2101, "none"),
                _emit_abs(0x8D, 0x2102, "none"),
                _emit_abs(0x8D, 0x2114, "none"),
            ]
        )
        feats = consoles.fingerprint_rom(code, swap)
        self.assertEqual(feats, ["spu_code", "spu_ctrl", "vram_dma"])

    def test_detects_vt4ffx_without_vt369_false_positives(self) -> None:
        swap = "d6_d7_d1_d2"
        code = b"".join(
            [
                _emit_abs(0x8D, 0x4FF0, swap),
                _emit_abs(0x8D, 0x4FF6, swap),
                _emit_abs(0x8D, 0x4FF7, swap),
                _emit_abs(0x8D, 0x4FF8, swap),
            ]
        )
        feats = consoles.fingerprint_rom(code, swap)
        self.assertEqual(feats, ["vt4ffx_lcd"])
        self.assertEqual(consoles.infer_soc("unknown", feats, "none"), "vt4ffx")

    def test_sparse_noise_does_not_trigger_clusters(self) -> None:
        # Single isolated writes separated by > 256 bytes should not trigger clusters
        rom = (
            _emit_abs(0x8D, 0x4330)
            + b"\x00" * 300
            + _emit_abs(0x8D, 0x4331)
            + b"\x00" * 300
            + _emit_abs(0x8D, 0x4135)
        )
        self.assertEqual(consoles.fingerprint_rom(rom, "none"), [])

    def test_infer_soc_preserves_vt389(self) -> None:
        self.assertEqual(
            consoles.infer_soc("vt389", ["spu_ctrl", "spu_code"], "vt369_std"),
            "vt389",
        )
        self.assertEqual(
            consoles.infer_soc("vt36x_unknown", ["spu_ctrl"], "unknown"),
            "vt369",
        )


class ValidationAndCliTests(unittest.TestCase):
    def test_valid_registry_passes(self) -> None:
        doc = _sample_registry([_sample_entry("alpha"), _sample_entry("beta")])
        self.assertEqual(consoles.validate_registry(doc), [])

    def test_rejects_schema_violations(self) -> None:
        self.assertTrue(consoles.validate_registry([]))
        bad_ver = _sample_registry()
        bad_ver["schema_version"] = 99
        self.assertTrue(consoles.validate_registry(bad_ver))

        unsorted = _sample_registry([_sample_entry("zeta"), _sample_entry("alpha")])
        self.assertTrue(
            any("sorted" in err for err in consoles.validate_registry(unsorted))
        )

        dup = _sample_registry([_sample_entry("dup"), _sample_entry("dup")])
        self.assertTrue(
            any("duplicate" in err for err in consoles.validate_registry(dup))
        )

        bad_enum = _sample_registry(
            [
                _sample_entry(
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
        errs = consoles.validate_registry(bad_enum)
        self.assertGreaterEqual(len(errs), 8)

    def test_cli_validate_scan_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg_path = root / "consoles.json"
            doc = _sample_registry([_sample_entry("board_a", soc="vt36x_unknown")])
            reg_path.write_text(consoles.format_registry(doc), encoding="utf-8")

            # Validate canonical registry
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(["validate", "--registry", str(reg_path)])
            self.assertEqual(rc, 0)
            self.assertIn("OK: 1 consoles", out.getvalue())

            # Non-canonical formatting is rejected
            reg_path.write_text(json.dumps(doc), encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                rc = consoles.main(["validate", "--registry", str(reg_path)])
            self.assertEqual(rc, 1)
            self.assertIn("canonically formatted", err.getvalue())

            # Restore canonical file and build synthetic roms/<id>/
            reg_path.write_text(consoles.format_registry(doc), encoding="utf-8")
            roms_dir = root / "roms"
            bdir = roms_dir / "board_a"
            bdir.mkdir(parents=True)
            rom_bytes = bytearray(b"\xff" * (1024 * 1024))
            snippet = (
                _emit_lda_sta(0x0D, 0x4162)
                + _emit_abs(0x8D, 0x4034)
                + _emit_abs(0x8D, 0x4024)
            )
            rom_bytes[0x200 : 0x200 + len(snippet)] = snippet
            rom_path = bdir / "flash.bin"
            rom_path.write_bytes(rom_bytes)
            orig_bytes = rom_path.read_bytes()

            # Also add a new unknown board dir to test --add
            ndir = roms_dir / "board_b"
            ndir.mkdir()
            (ndir / "new.bin").write_bytes(b"\xff" * (2 * 1024 * 1024))

            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    [
                        "scan",
                        str(roms_dir),
                        "--registry",
                        str(reg_path),
                        "--update",
                        "--add",
                    ]
                )
            self.assertEqual(rc, 0)
            # Source dump must never be modified
            self.assertEqual(rom_path.read_bytes(), orig_bytes)

            updated = json.loads(reg_path.read_text(encoding="utf-8"))
            self.assertEqual(len(updated["consoles"]), 2)
            ba = updated["consoles"][0]
            self.assertEqual(ba["id"], "board_a")
            self.assertEqual(ba["soc"], "vt369")
            self.assertEqual(ba["flash_mib"], 1)
            self.assertEqual(ba["evidence"], "observed")
            self.assertEqual(ba["features"], ["spu_ctrl", "vram_dma"])

            # Summary JSON filter
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    [
                        "summary",
                        "--registry",
                        str(reg_path),
                        "--soc",
                        "vt369",
                        "--observed-only",
                        "--format",
                        "json",
                    ]
                )
            self.assertEqual(rc, 0)
            summary = json.loads(out.getvalue())
            self.assertEqual(summary["total"], 1)
            self.assertEqual(summary["ids"], ["board_a"])

    def test_scan_refuses_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty_board"
            empty.mkdir()
            with self.assertRaises(ValueError):
                consoles.scan_board_dir(empty)

    def test_lookup_opcode_swap_and_regs_cli(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg_path = root / "consoles.json"
            doc = _sample_registry(
                [
                    _sample_entry("board_swap", opcode_swap="d1_d4"),
                    _sample_entry("board_unk", opcode_swap="unknown"),
                ]
            )
            reg_path.write_text(consoles.format_registry(doc), encoding="utf-8")

            roms_dir = root / "roms"
            sdir = roms_dir / "board_swap"
            sdir.mkdir(parents=True)
            rom_bytes = bytearray(b"\xff" * 65536)
            # Swapped video setup: LDA #$0B; STA $201D; LDA #$0F; STA $201E; STA $201C
            vid = (
                _emit_lda_sta(0x0B, 0x201D, "d1_d4")
                + _emit_lda_sta(0x0F, 0x201E, "d1_d4")
                + _emit_abs(0x8D, 0x201C, "d1_d4")
            )
            # Unswapped embedded SPU code: LDA #$98; STA $2400; LDA #$00; STA $2401
            spu = _emit_lda_sta(0x98, 0x2400, "none") + _emit_lda_sta(
                0x00, 0x2401, "none"
            )
            rom_bytes[0x100 : 0x100 + len(vid)] = vid
            rom_bytes[0x400 : 0x400 + len(spu)] = spu
            rom_path = sdir / "flash.bin"
            rom_path.write_bytes(rom_bytes)

            udir = roms_dir / "board_unk"
            udir.mkdir()
            (udir / "unk.bin").write_bytes(b"\xff" * 65536)

            # Auto-lookup by parent dir and explicit console id
            self.assertEqual(
                consoles.lookup_opcode_swap(
                    image_path=rom_path, registry_path=reg_path
                ),
                ("board_swap", "d1_d4"),
            )
            self.assertEqual(
                consoles.lookup_opcode_swap(
                    console_id="board_unk", registry_path=reg_path
                ),
                ("board_unk", "unknown"),
            )
            with self.assertRaises(ValueError):
                consoles.lookup_opcode_swap(
                    console_id="no_such_board", registry_path=reg_path
                )

            # Video group uses board_swap's d1_d4 and skips unknown-swap board
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    [
                        "regs",
                        str(roms_dir),
                        "--group",
                        "video",
                        "--registry",
                        str(reg_path),
                    ]
                )
            self.assertEqual(rc, 0)
            rep = json.loads(out.getvalue())
            by_id = {b["id"]: b for b in rep["boards"]}
            self.assertEqual(by_id["board_swap"]["opcode_swap"], "d1_d4")
            self.assertEqual(
                by_id["board_swap"]["registers"]["$201D"]["$0B"]["count"], 1
            )
            self.assertEqual(
                by_id["board_swap"]["registers"]["$201D"]["$0B"]["decoded"],
                "VT_VID1_SPR_NEG | VT_VID1_SPR_W16 | VT_VID1_SPR_128",
            )
            self.assertEqual(
                by_id["board_swap"]["registers"]["$201C"]["dyn"]["count"], 1
            )
            self.assertTrue(by_id["board_unk"]["skipped"])

            # SPU group scans unswapped even on d1_d4 and unknown boards
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    [
                        "regs",
                        str(rom_path),
                        "--group",
                        "spu",
                        "--registry",
                        str(reg_path),
                    ]
                )
            self.assertEqual(rc, 0)
            spu_rep = json.loads(out.getvalue())
            self.assertEqual(
                spu_rep["boards"][0]["registers"]["$2400"]["$98"]["count"], 1
            )
            self.assertEqual(
                spu_rep["boards"][0]["registers"]["$2400"]["$98"]["decoded"],
                "SPU_ADPCM_DEC_EN | SPU_ADPCM_PAGE_MSK=$18",
            )

            # Symbolic --reg resolves names and auto-detects SPU bus
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    [
                        "regs",
                        str(rom_path),
                        "--reg",
                        "SPU_ADPCM_ADDR_HI",
                        "--registry",
                        str(reg_path),
                    ]
                )
            self.assertEqual(rc, 0)
            sym_rep = json.loads(out.getvalue())
            self.assertTrue(sym_rep["boards"][0]["spu"])
            self.assertEqual(
                sym_rep["boards"][0]["registers"]["$2400"]["$98"]["count"], 1
            )

            # Mixing CPU and SPU register names in one query is refused
            err = io.StringIO()
            with redirect_stderr(err):
                rc = consoles.main(
                    [
                        "regs",
                        str(rom_path),
                        "--reg",
                        "VT_EXT_VID1",
                        "--reg",
                        "SPU_ADPCM_ADDR_HI",
                        "--registry",
                        str(reg_path),
                    ]
                )
            self.assertEqual(rc, 1)
            self.assertIn("cannot mix CPU and SPU", err.getvalue())

            # Custom --reg + --group conflict is refused
            err = io.StringIO()
            with redirect_stderr(err):
                rc = consoles.main(
                    [
                        "regs",
                        str(rom_path),
                        "--group",
                        "video",
                        "--reg",
                        "$201D",
                        "--registry",
                        str(reg_path),
                    ]
                )
            self.assertEqual(rc, 1)
            self.assertIn("not both", err.getvalue())


if __name__ == "__main__":
    unittest.main()
