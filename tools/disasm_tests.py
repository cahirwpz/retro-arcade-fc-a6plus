"""Synthetic tests for disasm.py and tracked da65 .info/.inc maps."""

import tempfile
import unittest
from pathlib import Path

import disasm


class DisasmMapTests(unittest.TestCase):
    def test_tracked_inc_files_have_inline_comments(self):
        inc_files = sorted(disasm.DISASM_DIR.glob("*.inc")) + sorted(
            (disasm.REPO_ROOT / "src" / "inc" / "regs").glob("*.inc")
        )
        self.assertGreaterEqual(len(inc_files), 7)
        for inc in inc_files:
            with self.subTest(inc=str(inc.relative_to(disasm.REPO_ROOT))):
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

    def test_static_info_validation_rejects_bad_ranges_and_labels(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            base = (
                'GLOBAL { CPU "6502"; STARTADDR $E000; INPUTOFFS $0000; '
                "INPUTSIZE $0010; COMMENTS 4; };\n"
            )
            cases = [
                (
                    "overlap.info",
                    base
                    + "RANGE { START $E000; END $E005; TYPE Code; };\n"
                    + "RANGE { START $E005; END $E00F; TYPE Code; };\n",
                ),
                (
                    "oob_range.info",
                    base + "RANGE { START $E000; END $E010; TYPE Code; };\n",
                ),
                (
                    "oob_label.info",
                    base
                    + 'LABEL { NAME "bad"; ADDR $E010; };\n'
                    + "RANGE { START $E000; END $E00F; TYPE Code; };\n",
                ),
                (
                    "skip_label.info",
                    base
                    + 'LABEL { NAME "in_skip"; ADDR $E008; };\n'
                    + "RANGE { START $E000; END $E007; TYPE Code; };\n"
                    + "RANGE { START $E008; END $E00F; TYPE Skip; };\n",
                ),
                (
                    "dup_label.info",
                    base
                    + 'LABEL { NAME "a"; ADDR $E000; };\n'
                    + 'LABEL { NAME "b"; ADDR $E000; };\n',
                ),
            ]
            for name, content in cases:
                with self.subTest(case=name):
                    path = root / name
                    path.write_text(content, encoding="utf-8")
                    with self.assertRaises(ValueError):
                        disasm.parse_segment(path)

    def test_rejects_asminc_label_collision(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_dir = root / "disasm"
            map_dir.mkdir()
            (map_dir / "hw.inc").write_text(
                "SHARED_PORT = $E000 ; collides with segment label\n", encoding="utf-8"
            )
            (map_dir / "dup.info").write_text(
                'GLOBAL { CPU "6502"; STARTADDR $E000; INPUTOFFS $0000; '
                "INPUTSIZE $0004; COMMENTS 4; };\n"
                'ASMINC { FILE "disasm/hw.inc"; };\n'
                'LABEL { NAME "seg_entry"; ADDR $E000; };\n'
                "RANGE { START $E000; END $E003; TYPE Code; };\n",
                encoding="utf-8",
            )
            img = root / "synth.u3"
            img.write_bytes(bytes([0xEA] * 4))
            with self.assertRaisesRegex(ValueError, "collides"):
                disasm.render(
                    img, "dup", disasm_dir=map_dir, cwd=root, allow_unknown=True
                )

    def test_lint_catches_mid_instruction_labels_and_illegal_bytes(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            map_dir = root / "disasm"
            map_dir.mkdir()
            # $E000: A9 00 (LDA #$00), $E002: 4C 05 E0 (JMP $E005 -> mid-insn!),
            # $E005: 02 02 (illegal NMOS opcodes), $E007: 60 (RTS)
            # Named label bad_entry sits at $E001 (inside LDA #$00).
            (map_dir / "linty.info").write_text(
                'GLOBAL { CPU "6502"; STARTADDR $E000; INPUTOFFS $0000; '
                "INPUTSIZE $0008; COMMENTS 4; };\n"
                'LABEL { NAME "bad_entry"; ADDR $E001; };\n'
                "RANGE { START $E000; END $E007; TYPE Code; };\n",
                encoding="utf-8",
            )
            img = root / "synth.u3"
            img.write_bytes(bytes([0xA9, 0x00, 0x4C, 0x01, 0xE0, 0x02, 0x02, 0x60]))

            reports = disasm.lint_segments(
                img, ["linty"], disasm_dir=map_dir, cwd=root, allow_unknown=True
            )
            self.assertEqual(len(reports), 1)
            rep = reports[0]
            err_kinds = [e["kind"] for e in rep["errors"]]
            warn_kinds = [w["kind"] for w in rep["warnings"]]
            self.assertIn("named-mid-instruction", err_kinds)
            self.assertIn("code-illegal-byte", warn_kinds)

            # Fix the label ($E000) and split $E005-$E006 as ByteTable -> clean!
            (map_dir / "linty.info").write_text(
                'GLOBAL { CPU "6502"; STARTADDR $E000; INPUTOFFS $0000; '
                "INPUTSIZE $0008; COMMENTS 4; };\n"
                'LABEL { NAME "good_entry"; ADDR $E000; };\n'
                "RANGE { START $E000; END $E004; TYPE Code; };\n"
                "RANGE { START $E005; END $E006; TYPE ByteTable; };\n"
                "RANGE { START $E007; END $E007; TYPE Code; };\n",
                encoding="utf-8",
            )
            img.write_bytes(bytes([0xA9, 0x00, 0x4C, 0x00, 0xE0, 0x02, 0x02, 0x60]))
            clean = disasm.lint_segments(
                img, ["linty"], disasm_dir=map_dir, cwd=root, allow_unknown=True
            )[0]
            self.assertEqual(clean["errors"], [])
            self.assertEqual(clean["warnings"], [])

    def test_render_range_and_refusals(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # 16-byte image: padding + STA $410B; RTS + vectors at $FFFA-$FFFF
            img = root / "range.u3"
            body = bytes([0xEA, 0xEA, 0x8D, 0x0B, 0x41, 0x60]) + bytes(
                [0x00, 0xE0, 0xF0, 0xFF, 0x03, 0xE0]
            )
            img.write_bytes(b"\x00\x00\x00\x00" + body)

            # Refuses unknown image without allow_unknown
            with self.assertRaises(ValueError):
                disasm.render_range(img, offset=4, size=len(body), start_addr=0xFFF4)

            listing = disasm.render_range(
                img, offset=4, size=len(body), start_addr=0xFFF4, allow_unknown=True
            )
            self.assertIn("VT_PRG_CTRL", listing)
            self.assertIn(".addr", listing)

            # Refuses invalid offset, size, or 6502 address overflow
            for kwargs in [
                {"offset": -1, "size": 4, "start_addr": 0x8000},
                {"offset": 0, "size": 0, "start_addr": 0x8000},
                {"offset": 0, "size": 16, "start_addr": 0xFFF8},
                {"offset": 100, "size": 4, "start_addr": 0x8000},
            ]:
                with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                    disasm.render_range(img, allow_unknown=True, **kwargs)
