"""Synthetic tests for disasm.py and tracked da65 .info/.inc maps."""

import tempfile
import unittest
from pathlib import Path

import disasm


class DisasmMapTests(unittest.TestCase):
    def test_tracked_inc_files_have_inline_comments(self):
        inc_files = sorted(disasm.DISASM_DIR.glob("*.inc"))
        self.assertGreaterEqual(len(inc_files), 3)
        for inc in inc_files:
            with self.subTest(inc=inc.name):
                disasm.validate_inc(inc)

    def test_tracked_info_files_run_cleanly_on_synthetic_image(self):
        segments = disasm.list_segments()
        self.assertGreaterEqual(len(segments), 9)
        needed = max(s.input_offs + s.input_size for s in segments)
        self.assertLessEqual(needed, disasm.REFERENCE_FLASH_BYTES)

        with tempfile.TemporaryDirectory() as td:
            synth = Path(td) / "synthetic.u3"
            # NOP-filled synthetic buffer; never touches any private dump.
            synth.write_bytes(bytes([0xEA]) * needed)
            for seg in segments:
                with self.subTest(segment=seg.name):
                    listing = disasm.render(synth, seg.name, allow_unknown=True)
                    self.assertIn('.setcpu "6502"', listing)

    def test_rejects_commentless_inc_line(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.inc"
            bad.write_text("VT_PRG_SIZE = $410B\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                disasm.validate_inc(bad)

    def test_rejects_malformed_info(self):
        with tempfile.TemporaryDirectory() as td:
            bad = Path(td) / "bad.info"
            bad.write_text("RANGE { START $8000; END $8001; TYPE Code; };\n")
            with self.assertRaises(ValueError):
                disasm.parse_segment(bad)

    def test_label_resolution_and_refusals_on_synthetic_fixture(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_dir = root / "disasm"
            map_dir.mkdir()
            (map_dir / "hw.inc").write_text(
                "VT_PRG_SIZE = $410B ; PRG bank size\n", encoding="utf-8"
            )
            (map_dir / "ram.inc").write_text(
                "MENU_P1_PAD = $0029 ; joypad 1\n", encoding="utf-8"
            )
            (map_dir / "tiny.info").write_text(
                'GLOBAL { CPU "6502"; STARTADDR $E000; INPUTOFFS $0000; '
                "INPUTSIZE $0008; COMMENTS 4; };\n"
                'ASMINC { FILE "disasm/hw.inc"; };\n'
                'ASMINC { FILE "disasm/ram.inc"; };\n'
                "RANGE { START $E000; END $E007; TYPE Code; };\n",
                encoding="utf-8",
            )
            # LDA $29; STA $410B; RTS; NOP; NOP
            img = root / "synth.u3"
            img.write_bytes(bytes([0xA5, 0x29, 0x8D, 0x0B, 0x41, 0x60, 0xEA, 0xEA]))

            with self.assertRaises(ValueError):
                disasm.render(img, "tiny", disasm_dir=map_dir, cwd=root)

            out = disasm.render(
                img, "tiny", disasm_dir=map_dir, cwd=root, allow_unknown=True
            )
            self.assertIn("MENU_P1_PAD", out)
            self.assertIn("VT_PRG_SIZE", out)

            with self.assertRaises(ValueError):
                disasm.render(
                    img, "missing", disasm_dir=map_dir, cwd=root, allow_unknown=True
                )

            short = root / "short.u3"
            short.write_bytes(b"\xea\xea")
            with self.assertRaises(ValueError):
                disasm.render(
                    short, "tiny", disasm_dir=map_dir, cwd=root, allow_unknown=True
                )

            out_dir = root / "out"
            written = disasm.write_listings(
                img,
                ["tiny"],
                out_dir,
                disasm_dir=map_dir,
                cwd=root,
                allow_unknown=True,
            )
            self.assertEqual(len(written), 1)
            self.assertTrue((out_dir / "tiny.s").is_file())

            with self.assertRaises(ValueError):
                disasm.write_listings(
                    img,
                    ["tiny"],
                    out_dir,
                    disasm_dir=map_dir,
                    cwd=root,
                    allow_unknown=True,
                )

            written2 = disasm.write_listings(
                img,
                ["tiny"],
                out_dir,
                disasm_dir=map_dir,
                cwd=root,
                force=True,
                allow_unknown=True,
            )
            self.assertEqual(len(written2), 1)
