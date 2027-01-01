"""Synthetic unit tests for tools/consoles.py."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

import consoles
from vt369lib import doctable, opcodes, registry
from vt369lib.registry_tests import sample_entry, sample_registry
from vt369lib.regscan_tests import CPU_CTRL, DB, DMA_CTRL, DMA_GO, PRG_CTRL, asm, pad


def _emit_abs(op: int, addr: int, swap: str = "none") -> bytes:
    return bytes((opcodes.swap_opcode(op, swap), addr & 0xFF, (addr >> 8) & 0xFF))


def _emit_lda_sta(val: int, addr: int, swap: str = "none") -> bytes:
    return bytes((opcodes.swap_opcode(0xA9, swap), val)) + _emit_abs(0x8D, addr, swap)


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


class CliTests(unittest.TestCase):
    def test_cli_validate_scan_and_summary(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg_path = root / "consoles.json"
            doc = sample_registry([sample_entry("board_a", soc="vt36x_unknown")])
            reg_path.write_text(registry.format_registry(doc), encoding="utf-8")

            # Validate canonical registry
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(["validate", "--registry", str(reg_path)])
            self.assertEqual(rc, 0)
            self.assertIn("OK: 1 consoles", out.getvalue())

            # The table in dumps.md must match
            page = root / "dumps.md"
            page.write_text("\n".join(doctable.markers("docs/consoles.json", "dumps")))
            args = ["--registry", str(reg_path)]
            err = io.StringIO()
            with redirect_stderr(err), redirect_stdout(io.StringIO()):
                self.assertEqual(consoles.main(["validate", *args]), 1)
                self.assertEqual(consoles.main(["generate", *args]), 0)
                self.assertEqual(consoles.main(["validate", *args]), 0)
            self.assertIn("stale table", err.getvalue())

            # Non-canonical formatting is rejected
            reg_path.write_text(json.dumps(doc), encoding="utf-8")
            err = io.StringIO()
            with redirect_stderr(err):
                rc = consoles.main(["validate", "--registry", str(reg_path)])
            self.assertEqual(rc, 1)
            self.assertIn("canonically formatted", err.getvalue())

            # Restore canonical file and build synthetic roms/<id>/
            reg_path.write_text(registry.format_registry(doc), encoding="utf-8")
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
            self.assertEqual(ba["evidence"], "dump")
            self.assertEqual(ba["features"], ["spu_ctrl", "vram_dma"])

            # A console run outranks the dump that a later scan reads
            ba["evidence"] = "observed"
            reg_path.write_text(registry.format_registry(updated), encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                consoles.main(
                    ["scan", str(roms_dir), "--registry", str(reg_path), "--update"]
                )
            rescanned = json.loads(reg_path.read_text(encoding="utf-8"))["consoles"]
            labels = [c["evidence"] for c in rescanned]
            self.assertEqual(labels, ["observed", "dump"])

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
                        "--dumped-only",
                        "--format",
                        "json",
                    ]
                )
            self.assertEqual(rc, 0)
            summary = json.loads(out.getvalue())
            self.assertEqual(summary["total"], 1)
            self.assertEqual(summary["ids"], ["board_a"])

    def test_scan_accepts_an_unknown_opcode_swap(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            reg_path = root / "consoles.json"
            doc = sample_registry([sample_entry("board_unk", opcode_swap="unknown")])
            reg_path.write_text(registry.format_registry(doc), encoding="utf-8")
            (root / "roms" / "board_unk").mkdir(parents=True)
            spu = b"".join(_emit_abs(0x8D, 0x2800 + i) for i in range(4))
            (root / "roms" / "board_unk" / "f.bin").write_bytes(spu.ljust(65536))
            out = io.StringIO()
            with redirect_stdout(out):
                rc = consoles.main(
                    ["scan", str(root / "roms"), "--registry", str(reg_path)]
                )
        self.assertEqual(rc, 0)
        self.assertEqual(
            json.loads(out.getvalue())["boards"][0]["features"], ["spu_code"]
        )

    def test_broken_register_files_only_affect_register_commands(self) -> None:
        broken = ValueError("invalid register definitions")
        consoles._reg_db.cache_clear()
        self.addCleanup(consoles._reg_db.cache_clear)
        out, err = io.StringIO(), io.StringIO()
        with (
            mock.patch.object(consoles.regdb, "load_all", side_effect=broken),
            redirect_stdout(out),
            redirect_stderr(err),
        ):
            self.assertEqual(consoles.main(["validate"]), 0)
            self.assertEqual(consoles.main(["regs", "roms"]), 1)
        self.assertIn("invalid register definitions", err.getvalue())

    def test_regs_refuses_an_unknown_group(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            self.assertEqual(consoles.main(["regs", "roms", "--group", "nope"]), 1)
        self.assertIn("unknown register group", err.getvalue())

    def test_scan_refuses_empty_directory(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty = Path(tmp) / "empty_board"
            empty.mkdir()
            with self.assertRaises(ValueError):
                consoles.scan_board_dir(empty)

    def test_regs_cli(self) -> None:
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


class ViewTests(unittest.TestCase):
    def test_tuples_keep_the_last_value_and_sequence_keeps_the_order(self) -> None:
        code = pad(
            asm(
                (0xA9, 1),
                (0x8D, DMA_CTRL),
                (0xA9, 2),
                (0x8D, DMA_GO),
                (0xA9, 3),
                (0x8D, DMA_GO),
                (0x60,),
            )
        )
        regs = (DMA_CTRL, DMA_GO)
        tuples = consoles.survey_blocks(code, "tuples", regs=regs)["none"]
        self.assertEqual(list(tuples), ["OAMDMA=$03 VT_DMA_CTRL=$01"])
        order = consoles.survey_blocks(code, "sequence", regs=regs)["none"]
        self.assertEqual(list(order), ["VT_DMA_CTRL=$01 OAMDMA=$02 OAMDMA=$03"])

    def test_unlisted_needs_two_listed_neighbours(self) -> None:
        listed = {r.addr for m in DB.modules for r in m.regs}
        unknown = next(a for a in range(CPU_CTRL, CPU_CTRL + 0x100) if a not in listed)
        near = asm((0x8D, CPU_CTRL), (0x8D, unknown), (0x8D, PRG_CTRL), (0x60,))
        found = consoles.survey_blocks(pad(near), "unlisted")
        self.assertEqual(list(found), [f"${unknown:04X}"])
        alone = asm((0x8D, CPU_CTRL), (0x8D, unknown), (0x60,))
        self.assertEqual(consoles.survey_blocks(pad(alone), "unlisted"), {})

    def test_io_pages_come_from_the_register_files(self) -> None:
        for bus in ("cpu", "spu"):
            pages = {lo >> 8 for lo, _ in consoles._io_pages(bus)}
            want = {
                r.addr >> 8
                for m in DB.modules
                if m.bus == bus and m.emit_regs_inc
                for r in m.regs
            }
            self.assertEqual(pages, want)

    def test_refusals(self) -> None:
        with self.assertRaisesRegex(ValueError, "unknown view"):
            consoles.survey_blocks(b"", "nope", regs=(CPU_CTRL,))
        with self.assertRaisesRegex(ValueError, "at least one register"):
            consoles.survey_blocks(b"", "masks")
        with redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
            consoles.main(["regs", "roms", "--view", "nope"])


if __name__ == "__main__":
    unittest.main()
