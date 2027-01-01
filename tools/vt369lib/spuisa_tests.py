"""Synthetic unit tests for tools/vt369lib/spuisa.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vt369lib import hwgen, paths, spuisa
from vt369lib.regdb_tests import write_samples

GOOD = {"opcode": "0xC2", "mode": '"imp"', "desc": '"d"', "evidence": '"nes"'}


def op(name: str = "spu_abc", **keys: str) -> str:
    body = "\n".join(f"{k} = {v}" for k, v in (GOOD | keys).items() if v)
    return f"[op.{name}]\n{body}\n"


class SpuIsaTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write_samples(self.root)

    def load(self, *parts: str) -> tuple[tuple[spuisa.SpuOp, ...], list[str]]:
        text = "schema_version = 2\n" + "\n".join(parts)
        (self.root / "hwref" / spuisa.SOURCE).write_text(text, encoding="utf-8")
        return spuisa.load(self.root)

    def test_no_file_means_no_outputs(self) -> None:
        self.assertEqual(spuisa.load(self.root), ((), []))
        self.assertEqual(spuisa.render((), "; "), {})

    def test_macros(self) -> None:
        ops, errors = self.load(
            op(note='["why"]'),
            op("spu_word", opcode="0xB7", mode='"aby"'),
            op("spu_zero", opcode="0xA7", mode='"izy"'),
            op("spu_jump", opcode="0x80", mode='"rel"'),
        )
        self.assertEqual(errors, [])
        lines = spuisa.render(ops, "; ")[spuisa.HEADER].splitlines()
        text = [" ".join(line.split()) for line in lines]
        i = text.index("; why")
        want = [".macro spu_abc ; $C2: d", ".byte $C2", ".endmacro"]
        self.assertEqual(text[i + 1 : i + 4], want)
        self.assertIn(".macro spu_word addr ; $B7 lo hi: d", text)
        self.assertIn(".byte $A7, <(zp)", text)
        self.assertTrue(any('"spu_jump out of range"' in line for line in text))

    def test_generator_writes_the_header(self) -> None:
        self.load(op())
        hwgen.generate_outputs(self.root)
        header = self.root / paths.INC / spuisa.HEADER
        header.write_text(header.read_text().replace("$C2", "$C3"))
        self.assertIn("stale generated file", hwgen.check_outputs(self.root)[0])

    def test_refusals(self) -> None:
        cases = {
            "unexpected key 'oops'": (op(oops="1"),),
            "missing desc": (op(desc=""),),
            "opcode must be int": (op(opcode='"C2"'),),
            "must fit one byte": (op(opcode="0x100"),),
            "invalid mode 'zp'": (op(mode='"zp"'),),
            "invalid evidence": (op(evidence='"guess"'),),
            "sets must be": (op(sets='"sp"'),),
            "must look like spu_abc": (op("phx"),),
            "$C2 is spu_abc": (op(), op("spu_def")),
            "failed to parse": ("[op",),
        }
        for want, parts in cases.items():
            with self.subTest(want=want):
                _, errors = self.load(*parts)
                self.assertIn(want, "\n".join(errors))
                self.assertTrue(hwgen.check_outputs(self.root))


if __name__ == "__main__":
    unittest.main()
