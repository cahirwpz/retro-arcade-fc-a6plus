"""Synthetic tests for disasm.py and tracked da65 .info/.inc maps."""

import tempfile
import unittest
from pathlib import Path

from vt369lib import boards, disasm, firmware, opcodes, paths


def render(image: Path, name: str, **options) -> str:
    dis = disasm.Disassembler(image, **options)
    return dis.listing(dis.select([name])[0])


def render_range(
    image: Path, *, offset: int, size: int, start_addr: int, cpu="6502", **options
) -> str:
    segment = disasm.range_segment(offset, size, start_addr, cpu)
    return disasm.Disassembler(image, **options).listing(segment)


def lint(image: Path, names: list[str] | None, **options) -> list[dict]:
    dis = disasm.Disassembler(image, **options)
    return [disasm.lint_listing(dis.listing(s), s) for s in dis.select(names)]


class DisasmMapTests(unittest.TestCase):
    def test_tracked_inc_files_have_inline_comments(self):
        inc_files = sorted(disasm.DISASM_DIR.rglob("*.inc")) + sorted(
            (paths.REPO_ROOT / "src" / "inc" / "regs").glob("*.inc")
        )
        self.assertGreaterEqual(len(inc_files), 7)
        for inc in inc_files:
            with self.subTest(inc=str(inc.relative_to(paths.REPO_ROOT))):
                disasm.validate_inc(inc)

    def test_tracked_info_files_run_cleanly_on_synthetic_image(self):
        for board_id, profile in boards.known_boards().items():
            board_dir = disasm.board_disasm_dir(board_id)
            if not board_dir.is_dir():
                continue
            segments = disasm.list_segments(board=board_id)
            flash = [s for s in segments if s.cpu != disasm.SPU_CPU]
            if not flash:
                continue
            needed = max(s.input_offs + s.input_size for s in flash)
            self.assertLessEqual(needed, profile.flash_bytes)

            with tempfile.TemporaryDirectory() as td:
                flash_image = Path(td) / f"{board_id}_synth.bin"
                # NOP-filled synthetic buffers; never touch any private dump.
                flash_image.write_bytes(bytes([0xEA]) * needed)
                on_die_image = Path(td) / "on_die.bin"
                on_die_image.write_bytes(bytes([0xEA]) * firmware.ON_DIE_ROM_BYTES)
                for seg in segments:
                    synth = flash_image if seg in flash else on_die_image
                    with self.subTest(board=board_id, segment=seg.name):
                        listing = render(
                            synth, seg.name, board=board_id, allow_unknown=True
                        )
                        self.assertIn('.setcpu "6502"', listing)

    def test_labels_locate_the_tables_that_vt369_decodes(self):
        for name in (*firmware.LCD_TABLES, firmware.MENU_GAME_BANK):
            with self.subTest(name=name):
                self.assertEqual(len(disasm.label_offsets("a6plus", name)), 1)
        self.assertEqual(disasm.label_offsets("gb50_150", "no_such_label"), ())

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
                render(img, "tiny", disasm_dir=map_dir, cwd=root)

            out = render(img, "tiny", disasm_dir=map_dir, cwd=root, allow_unknown=True)
            self.assertIn("MENU_P1_PAD", out)
            self.assertIn("VT_PRG_SIZE", out)

            with self.assertRaises(ValueError):
                render(img, "missing", disasm_dir=map_dir, cwd=root, allow_unknown=True)

            short = root / "short.u3"
            short.write_bytes(b"\xea\xea")
            with self.assertRaises(ValueError):
                render(short, "tiny", disasm_dir=map_dir, cwd=root, allow_unknown=True)

    def test_hash_in_a_quoted_comment_is_not_a_comment(self):
        segment = disasm.parse_info(
            "tiny.info",
            "GLOBAL { STARTADDR $E000; INPUTOFFS $0; INPUTSIZE 16; }; # note\n"
            'LABEL { NAME "a"; ADDR $E000; COMMENT "bank #3 }; x"; };\n'
            'LABEL { NAME "b"; ADDR $E001; };\n',
        )
        self.assertEqual([label.name for label in segment.labels], ["a", "b"])

    def test_info_errors_name_the_line(self):
        base = "GLOBAL { STARTADDR $E000; INPUTOFFS $0; INPUTSIZE 16; };\n# note\n"
        for bad, message in (
            ('LABEL { NAME "a"; ADDR $E000; }\nRANGE', "4: expected ;, got 'RANGE'"),
            ('LABEL { NAME "a"; ADDR $E000 };', "3: expected ;, got '}'"),
            ('LABEL { NAME "a"; ADDR $E0G0; };', "3: expected ;, got 'G0'"),
            ('LABEL {\n NAME "a;\n};', "4: expected string or number or word"),
            ('LABEL {\n NAME "a";', "4: expected word or }, got 'end of file'"),
            ("\n; stray", "4: expected word or end of file, got ';'"),
            ('LABEL { NAME "a"; };', "3: LABEL requires ADDR"),
            ('LABEL { NAME "a"; ADDR "b"; };', "3: LABEL ADDR must be a number"),
            ("ASMINC { FILE 1; };", "3: ASMINC FILE must be text"),
        ):
            with self.subTest(bad=bad), self.assertRaises(ValueError) as caught:
                disasm.parse_info("bad.info", base + bad)
            self.assertIn(f"bad.info:{message}", str(caught.exception))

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
                render(img, "dup", disasm_dir=map_dir, cwd=root, allow_unknown=True)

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

            reports = lint(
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
            clean = lint(
                img, ["linty"], disasm_dir=map_dir, cwd=root, allow_unknown=True
            )[0]
            self.assertEqual(clean["errors"], [])
            self.assertEqual(clean["warnings"], [])

    def _spu_fixture(self, root: Path, code: bytes, ranges: str = "") -> Path:
        map_dir = root / "disasm"
        map_dir.mkdir()
        (map_dir / "ram.inc").write_text("PTR = $0080 ; pointer\n", encoding="utf-8")
        (map_dir / "spu.info").write_text(
            f'GLOBAL {{ CPU "{disasm.SPU_CPU}"; STARTADDR $4000; INPUTOFFS $0000; '
            f"INPUTSIZE {len(code)}; COMMENTS 4; }};\n"
            'ASMINC { FILE "disasm/ram.inc"; };\n' + ranges,
            encoding="utf-8",
        )
        (map_dir / "main.info").write_text(
            'GLOBAL { CPU "6502"; STARTADDR $8000; INPUTOFFS $0000; '
            "INPUTSIZE $0010; COMMENTS 4; };\n",
            encoding="utf-8",
        )
        image = root / "on_die.bin"
        image.write_bytes(code.ljust(firmware.ON_DIE_ROM_BYTES, b"\x00"))
        return image

    def test_spu_opcodes_render_as_macros_with_real_bytes(self):
        code = bytes.fromhex(
            "c2d27a5a 628000 a780 b70080 bf0180 8002 a762 0234 3c60".replace(" ", "")
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image = self._spu_fixture(root, code)
            listing = render(
                image, "spu", disasm_dir=root / "disasm", cwd=root, allow_unknown=True
            )
            self.assertEqual(image.read_bytes()[: len(code)], code)
        lines = [" ".join(line.split()) for line in listing.splitlines()]
        for expected in [
            "spu_phx ; 4000 C2 .",
            "spu_phy ; 4001 D2 .",
            "spu_getdbk ; 4002 7A z",
            "spu_setdbk ; 4003 5A Z",
            "spu_adcx PTR ; 4004 62 80 00 b..",
            "spu_ldabank_idy PTR ; 4007 A7 80 ..",
            "spu_ldabank_aby $8000 ; 4009 B7 00 80 ...",
            "spu_ldabank_abx $8001 ; 400C BF 01 80 ...",
            "spu_bra L4013 ; 400F 80 02 ..",
            "spu_ldabank_idy $62 ; 4011 A7 62 .b",
            "L4013: .byte $02 ; 4013 02 .",
            "spu_plx ; 4014 34 4",
            "spu_ply ; 4015 3C <",
        ]:
            with self.subTest(line=expected):
                self.assertIn(expected, lines)

    def test_spu_opcode_lengths_match_da65(self):
        # $C2 filler: a length that is too short swaps an operand, which render()
        # rejects; one that is too long leaves a $C2 opcode as .byte.
        code = b"".join(bytes([op, 0xC2, 0xC2]) for op in range(256))
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image = self._spu_fixture(root, code)
            listing = render(
                image, "spu", disasm_dir=root / "disasm", cwd=root, allow_unknown=True
            )
        self.assertNotRegex(listing, r"\.byte\s+\$C2")
        for op, (_, macro) in opcodes.spu_opcodes().items():
            with self.subTest(opcode=hex(op)):
                where = f"{0x4000 + 3 * op:04X} {op:02X}"
                self.assertRegex(listing, rf"{macro}\b.*; {where}")

    def test_spu_data_ranges_keep_opcode_bytes(self):
        ranges = (
            "RANGE { START $4000; END $4001; TYPE ByteTable; };\n"
            "RANGE { START $4002; END $4002; TYPE Code; };\n"
        )
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image = self._spu_fixture(root, bytes([0xC2, 0x80, 0xC2]), ranges)
            listing = render(
                image, "spu", disasm_dir=root / "disasm", cwd=root, allow_unknown=True
            )
        self.assertIn("$C2,$80", listing)
        self.assertEqual(listing.count("spu_phx"), 1)

    def test_spu_segments_need_the_on_die_rom(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            image = self._spu_fixture(root, bytes([0xEA]) * 16)
            map_dir = root / "disasm"
            with self.assertRaisesRegex(ValueError, "unknown on-die ROM"):
                render(image, "spu", disasm_dir=map_dir, cwd=root)

            flash = root / "flash.u3"
            flash.write_bytes(bytes([0xEA]) * 0x2000)
            with self.assertRaisesRegex(ValueError, "4 KiB on-die"):
                render(flash, "spu", disasm_dir=map_dir, cwd=root, allow_unknown=True)
            # --all keeps only the maps that belong to the image.
            for path, expected in [(image, ["spu"]), (flash, ["main"])]:
                with self.subTest(image=path.name):
                    reports = lint(
                        path, None, disasm_dir=map_dir, cwd=root, allow_unknown=True
                    )
                    self.assertEqual([r["segment"] for r in reports], expected)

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
                render_range(img, offset=4, size=len(body), start_addr=0xFFF4)

            listing = render_range(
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
                    render_range(img, allow_unknown=True, **kwargs)

    def test_plain_cpu_ignores_the_board_swap(self):
        resolve = disasm.resolve_opcode_swap
        self.assertEqual(resolve(None, console="240in1ar"), "d1_d4")
        plain = {"console": "240in1ar", "cpu": disasm.PLAIN_CPU}
        self.assertEqual(resolve(None, **plain), "none")
        # An explicit --swap still wins.
        self.assertEqual(resolve(None, swap="d1_d4", **plain), "d1_d4")

    def test_render_range_auto_opcode_swap_and_spu_cpu(self):
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            # Build a d1_d4-swapped 6502 snippet where operands MUST NOT be swapped:
            # LDA #$A9; STA $201D; RTS
            # Raw bytes: swap(A9)=BB, imm A9 unchanged, swap(8D)=9F, $201D, swap(60)=60
            swapped_code = bytes(
                [
                    opcodes.swap_opcode(0xA9, "d1_d4"),
                    0xA9,
                    opcodes.swap_opcode(0x8D, "d1_d4"),
                    0x1D,
                    0x20,
                    opcodes.swap_opcode(0x60, "d1_d4"),
                ]
            )
            # Unswapped SPU snippet: spu_phx ($C2); LDA #$98; STA $2400; RTI
            spu_code = bytes([0xC2, 0xA9, 0x98, 0x8D, 0x00, 0x24, 0x40])

            # Put image under a directory matching a d1_d4 console id in consoles.json
            cdir = root / "240in1ar"
            cdir.mkdir()
            img = cdir / "synth.bin"
            img.write_bytes(b"\x00" * 16 + swapped_code + b"\x00" * 10 + spu_code)

            # Auto-detects d1_d4 from parent dir 240in1ar in docs/consoles.json
            listing = render_range(
                img,
                offset=16,
                size=len(swapped_code),
                start_addr=0xC000,
                allow_unknown=True,
            )
            self.assertIn("; Opcode swap: d1_d4", listing)
            self.assertIn("lda     #$A9", listing)
            self.assertIn("sta     VT_EXT_VID1", listing)
            self.assertIn("rts", listing)

            # SPU cpu mode ignores d1_d4 swap and uses spu.inc + spu_* macros
            spu_off = 16 + len(swapped_code) + 10
            spu_listing = render_range(
                img,
                offset=spu_off,
                size=len(spu_code),
                start_addr=0x1800,
                cpu=disasm.SPU_CPU,
                allow_unknown=True,
            )
            self.assertNotIn("; Opcode swap:", spu_listing)
            self.assertIn("spu_phx", spu_listing)
            self.assertIn("SPU_ADPCM_ADDR_HI", spu_listing)

            # Explicit non-none --swap with vt3xx_spu is refused
            with self.assertRaisesRegex(ValueError, "never opcode-swapped"):
                render_range(
                    img,
                    offset=spu_off,
                    size=len(spu_code),
                    start_addr=0x1800,
                    cpu=disasm.SPU_CPU,
                    swap="d1_d4",
                    allow_unknown=True,
                )

            # Unknown console id is refused
            with self.assertRaisesRegex(ValueError, "unknown console id"):
                render_range(
                    img,
                    offset=16,
                    size=len(swapped_code),
                    start_addr=0xC000,
                    console="nonexistent_console_id",
                    allow_unknown=True,
                )
