"""Tests of the disassembler with synthetic code and the tracked maps."""

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

import disasm
from vt369lib import opcodes

INFO = """\
GLOBAL {{ CPU "{cpu}"; STARTADDR $8000; INPUTOFFS $10; INPUTSIZE ${size:X};
          COMMENTS 4; }};
"""


class ListingTests(unittest.TestCase):
    def setUp(self) -> None:
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.image = Path(temp.name) / "dump.bin"

    def render(self, code: bytes, extra: str = "", cpu: str = "6502", swap="none"):
        self.image.write_bytes(bytes(16) + code)
        text = INFO.format(cpu=cpu, size=len(code)) + extra
        return disasm.listing(self.image, disasm.parse("seg", text), swap)

    def test_undoes_the_opcode_swap_in_code_only(self) -> None:
        plain = bytes([0xA9, 0x8D, 0x8D, 0x00, 0x60])
        code = bytes(
            opcodes.swap_opcode(b, "d6_d7") if i in (0, 2) else b
            for i, b in enumerate(plain)
        )
        ranges = """\
RANGE { START $8000; END $8004; TYPE Code; };
RANGE { START $8005; END $8005; TYPE ByteTable; };
"""
        text = self.render(code + b"\x8d", ranges, swap="d6_d7")
        self.assertIn("2 code opcodes unswapped", text)
        self.assertRegex(text, r"lda\s+#\$8D")
        self.assertRegex(text, r"sta\s+L?\$?6000")
        self.assertRegex(text, r"\.byte\s+\$8D")
        text = self.render(plain, cpu=disasm.PLAIN_CPU, swap="d6_d7")
        self.assertRegex(text, r"lda\s+#\$8D")

    def test_spu_code(self) -> None:
        by_name = {name: op for op, (_, name) in opcodes.spu_opcodes().items()}
        code = bytes([by_name["spu_phx"], by_name["spu_ldabank_idy"], 0x12, 0x60])
        text = self.render(code, cpu=disasm.SPU_CPU)
        self.assertRegex(text, r"spu_phx\s+; 8000 C2")
        self.assertRegex(text, r"spu_ldabank_idy \$12\s+; 8001 A7 12")

    def test_refuses_wrong_maps_and_short_dumps(self) -> None:
        label = 'LABEL { NAME "mid"; ADDR $8001; };\n'
        label += "RANGE { START $8000; END $8002; TYPE Code; };\n"
        with self.assertRaisesRegex(ValueError, "mid is inside an instruction"):
            self.render(b"\xa9\x01\x60", label)
        with self.assertRaisesRegex(ValueError, "da65: .*seg"):
            self.render(b"\x60", 'LABEL { NAMEE "x"; };\n')
        segment = disasm.parse("seg", INFO.format(cpu="6502", size=64))
        with self.assertRaisesRegex(ValueError, "too short"):
            disasm.listing(self.image, segment, "none")

    def test_command(self) -> None:
        self.image.write_bytes(bytes([0xEA] * 0xFC) + b"\x00\xff\x00\xff")
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            args = ["--offset", "0", "--size", "256", "--start-addr", "0xff00"]
            self.assertEqual(disasm.main([str(self.image), *args]), 0)
            self.assertEqual(disasm.main([str(self.image), "--all"]), 1)
        self.assertRegex(out.getvalue(), r"\.addr\s+\$?L?FF00")
        self.assertIn("unknown dump", err.getvalue())


class MapTests(unittest.TestCase):
    def test_da65_accepts_every_tracked_map(self) -> None:
        # Blank dumps show syntax errors and wrong ranges without private data.
        with tempfile.TemporaryDirectory() as temp:
            image = Path(temp) / "blank.bin"
            for folder in sorted(p for p in disasm.MAPS.iterdir() if p.is_dir()):
                for seg in disasm.segments(folder.name).values():
                    with self.subTest(board=folder.name, segment=seg.name):
                        with image.open("wb") as file:
                            file.truncate(seg.offs)
                            file.seek(seg.offs)
                            file.write(b"\xea" * seg.size)
                        self.assertIn(".setcpu", disasm.listing(image, seg, "none"))


if __name__ == "__main__":
    unittest.main()
