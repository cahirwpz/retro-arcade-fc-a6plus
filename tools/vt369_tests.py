"""Synthetic CLI tests for the vt369 entry point."""

import contextlib
import hashlib
import io
import json
import tempfile
import unittest
from pathlib import Path

import vt369
from vt369lib.firmware_tests import fixture as lcd_fixture
from vt369lib.firmware_tests import games_fixture
from vt369lib.ines_tests import HEADER, SIZE
from vt369lib.sdcard_tests import SLOT, make_fixture


def run_cli(argv: list[str]) -> tuple[int, str, str]:
    stdout, stderr = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
        code = vt369.main(argv)
    return code, stdout.getvalue(), stderr.getvalue()


class CliTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def test_flash(self):
        flash = self.root / "flash.u3"
        data = b"synthetic flash"
        flash.write_bytes(data)
        code, out, err = run_cli(["flash", str(flash)])
        self.assertEqual((code, err), (0, ""))
        result = json.loads(out)
        self.assertEqual(result["bytes"], len(data))
        self.assertEqual(result["sha1"], hashlib.sha1(data).hexdigest())
        self.assertFalse(result["matches_reference"])

    def test_lcd_requires_offset_on_unknown_flash(self):
        flash = self.root / "flash.u3"
        flash.write_bytes(lcd_fixture())
        code, out, err = run_cli(["lcd", str(flash)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--offset", err)

    def test_lcd_with_explicit_offset(self):
        flash = self.root / "flash.u3"
        flash.write_bytes(lcd_fixture())
        code, out, err = run_cli(["lcd", str(flash), "--offset", "0x7"])
        self.assertEqual((code, err), (0, ""))
        result = json.loads(out)
        self.assertEqual(len(result["tables"]), 1)
        self.assertEqual(result["tables"][0]["offset"], "0x7")
        self.assertEqual(len(result["tables"][0]["commands"]), 19)

    def test_rom_valid_and_invalid(self):
        rom = self.root / "test.nes"
        rom.write_bytes(HEADER + bytes(SIZE - len(HEADER)))
        code, out, err = run_cli(["rom", str(rom)])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["mapper"], 4)

        rom.write_bytes(b"not-an-ines-rom")
        code, out, err = run_cli(["rom", str(rom)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("vt369:", err)

    def test_card_with_and_without_path(self):
        card = self.root / "card.img"
        offset = make_fixture(card)
        code, out, err = run_cli(["card", str(card)])
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["bits"], 16)

        code, out, err = run_cli(["card", str(card), "--path", SLOT])
        self.assertEqual((code, err), (0, ""))
        info = json.loads(out)["file"]
        self.assertEqual(info["offset"], hex(offset))
        self.assertTrue(info["contiguous"])
        self.assertEqual(info["ines"]["mapper"], 4)

    def test_card_reports_ines_error(self):
        card = self.root / "card.img"
        offset = make_fixture(card)
        raw = bytearray(card.read_bytes())
        raw[offset : offset + 4] = b"NOPE"
        card.write_bytes(raw)
        code, out, err = run_cli(["card", str(card), "--path", SLOT])
        self.assertEqual((code, err), (0, ""))
        self.assertIn("ines_error", json.loads(out)["file"])

    def test_inject_and_offset_refusal(self):
        card = self.root / "card.img"
        rom = self.root / "new.nes"
        output = self.root / "out.img"
        offset = make_fixture(card)
        rom.write_bytes(HEADER + bytes([0x5A]) * (SIZE - len(HEADER)))

        code, out, err = run_cli(
            [
                "inject",
                str(card),
                "--path",
                SLOT,
                "--rom",
                str(rom),
                "--expect-offset",
                "0x0",
                "--output",
                str(output),
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("offset", err)
        self.assertFalse(output.exists())

        code, out, err = run_cli(
            [
                "inject",
                str(card),
                "--path",
                SLOT,
                "--rom",
                str(rom),
                "--expect-offset",
                hex(offset),
                "--output",
                str(output),
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["file_offset"], hex(offset))
        self.assertTrue(output.is_file())

    def test_disasm_list_and_synthetic_render(self):
        code, out, err = run_cli(["disasm", "--list"])
        self.assertEqual((code, err), (0, ""))
        names = [s["name"] for s in json.loads(out)["segments"]]
        self.assertIn("bank_7f", names)
        self.assertIn("ram_0800", names)

        flash = self.root / "synth.u3"
        flash.write_bytes(bytes([0xEA]) * 0x100000)

        code, out, err = run_cli(["disasm", str(flash), "--segment", "bank_7f"])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--allow-unknown", err)

        out_file = self.root / "bank_7f.s"
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--segment",
                "bank_7f",
                "--allow-unknown",
                "--output",
                str(out_file),
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["segment"], "bank_7f")
        self.assertTrue(out_file.is_file())

    def test_disasm_output_dir(self):
        flash = self.root / "synth.u3"
        flash.write_bytes(bytes([0xEA]) * 0x100000)
        out_dir = self.root / "out"
        argv = ["disasm", str(flash), "--segment", "ram_0800", "--allow-unknown"]
        argv += ["--output-dir", str(out_dir), "--lint"]

        code, out, err = run_cli(argv)
        self.assertEqual((code, err), (0, ""))
        listing = out_dir / "ram_0800.s"
        self.assertEqual(
            json.loads(out)["written"],
            [
                {
                    "segment": "ram_0800",
                    "output": str(listing),
                    "bytes": listing.stat().st_size,
                    "errors": [],
                    "warnings": [],
                }
            ],
        )

        listing.write_text("keep", encoding="utf-8")
        code, out, err = run_cli(argv)
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--force", err)
        self.assertEqual(listing.read_text(encoding="utf-8"), "keep")

        code, _, err = run_cli([*argv, "--force"])
        self.assertEqual((code, err), (0, ""))
        self.assertNotEqual(listing.read_text(encoding="utf-8"), "keep")

    def test_disasm_all_refuses_a_short_image_before_writing(self):
        flash = self.root / "short.u3"
        flash.write_bytes(bytes([0xEA]) * 0x80000)
        out_dir = self.root / "out"
        argv = ["disasm", str(flash), "--all", "--allow-unknown"]
        code, out, err = run_cli([*argv, "--output-dir", str(out_dir)])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("image too small", err)
        self.assertFalse(out_dir.exists())

    def test_disasm_lint_and_strict_flags(self):
        flash = self.root / "synth.u3"
        flash.write_bytes(bytes([0xEA]) * 0x100000)

        code, out, err = run_cli(
            ["disasm", str(flash), "--segment", "bank_7f", "--strict"]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--lint", err)

        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--segment",
                "ram_0800",
                "--allow-unknown",
                "--lint",
                "--strict",
            ]
        )
        self.assertEqual((code, err), (0, ""))
        lint_rep = json.loads(out)["lint"][0]
        self.assertEqual(lint_rep["segment"], "ram_0800")
        self.assertEqual(lint_rep["errors"], [])
        self.assertEqual(lint_rep["warnings"], [])

    def test_disasm_adhoc_range_and_refusals(self):
        flash = self.root / "synth.u3"
        # STA $410B; RTS at offset 0x10
        flash.write_bytes(bytes(0x10) + bytes([0x8D, 0x0B, 0x41, 0x60]))

        # Missing --start-addr refused
        code, out, err = run_cli(
            ["disasm", str(flash), "--offset", "0x10", "--size", "4", "--allow-unknown"]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--start-addr", err)

        # Combining with --segment refused
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--segment",
                "bank_7f",
                "--offset",
                "0x10",
                "--size",
                "4",
                "--start-addr",
                "0x8000",
                "--allow-unknown",
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("combine", err)

        # Stdout rendering succeeds
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--offset",
                "0x10",
                "--size",
                "4",
                "--start-addr",
                "0x8000",
                "--allow-unknown",
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertIn("VT_PRG_CTRL", out)

        # File output + overwrite refusal
        dst = self.root / "adhoc.s"
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--offset",
                "0x10",
                "--size",
                "4",
                "--start-addr",
                "0x8000",
                "--allow-unknown",
                "--output",
                str(dst),
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["start_addr"], "$8000")
        self.assertTrue(dst.is_file())

        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--offset",
                "0x10",
                "--size",
                "4",
                "--start-addr",
                "0x8000",
                "--allow-unknown",
                "--output",
                str(dst),
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--force", err)

    def test_games_cli_json_tsv_and_refusals(self):
        flash = self.root / "games.u3"
        flash.write_bytes(games_fixture())

        # Unknown flash refused without --allow-unknown
        code, out, err = run_cli(["games", str(flash), "--offset", "0x0"])
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--allow-unknown", err)

        # JSON output to stdout
        code, out, err = run_cli(
            ["games", str(flash), "--offset", "0x0", "--allow-unknown"]
        )
        self.assertEqual((code, err), (0, ""))
        parsed = json.loads(out)
        self.assertEqual(parsed["count"], 2)
        self.assertEqual(parsed["games"][0]["title"], "Synth Alpha")

        # TSV output to file + overwrite refusal
        dst = self.root / "games.tsv"
        code, out, err = run_cli(
            [
                "games",
                str(flash),
                "--offset",
                "0x0",
                "--allow-unknown",
                "--format",
                "tsv",
                "--output",
                str(dst),
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertEqual(json.loads(out)["format"], "tsv")
        self.assertIn("Synth Beta", dst.read_text(encoding="utf-8"))

        code, out, err = run_cli(
            [
                "games",
                str(flash),
                "--offset",
                "0x0",
                "--allow-unknown",
                "--format",
                "tsv",
                "--output",
                str(dst),
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--force", err)

    def test_boards_command_and_board_flag_refusals(self):
        code, out, err = run_cli(["boards"])
        self.assertEqual((code, err), (0, ""))
        ids = [b["id"] for b in json.loads(out)["boards"]]
        self.assertIn("a6plus", ids)
        self.assertIn("gb50_150", ids)

        flash = self.root / "gb50.bin"
        flash.write_bytes(games_fixture())
        code, out, err = run_cli(
            ["games", str(flash), "--board", "gb50_150", "--allow-unknown"]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("no default menu offset", err)

    def test_disasm_swap_console_and_cpu_cli(self):
        # Build d5_d6-swapped LDA #$0F; STA $201D; RTI
        # swap_d5_d6(A9)=C9, swap_d5_d6(8D)=8D, swap_d5_d6(40)=20
        swapped = bytes([0xC9, 0x0F, 0x8D, 0x1D, 0x20, 0x20])
        flash = self.root / "swap.bin"
        flash.write_bytes(b"\x00" * 16 + swapped)

        # --console lpgm240 looks up d5_d6 in docs/consoles.json
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--offset",
                "0x10",
                "--size",
                "6",
                "--start-addr",
                "0xE000",
                "--console",
                "lpgm240",
                "--allow-unknown",
            ]
        )
        self.assertEqual((code, err), (0, ""))
        self.assertIn("; Opcode swap: d5_d6", out)
        self.assertIn("lda     #$0F", out)
        self.assertIn("sta     VT_EXT_VID1", out)
        self.assertIn("rti", out)

        # --cpu without --offset is refused
        code, out, err = run_cli(
            [
                "disasm",
                str(flash),
                "--segment",
                "bank_7f",
                "--cpu",
                "vt3xx_spu",
                "--allow-unknown",
            ]
        )
        self.assertEqual((code, out), (1, ""))
        self.assertIn("--cpu", err)
