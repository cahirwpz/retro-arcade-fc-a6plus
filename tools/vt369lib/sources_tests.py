"""Synthetic unit tests for tools/vt369lib/sources.py."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from vt369lib import doctable, hwgen, registry, sources
from vt369lib.regdb_tests import write_samples
from vt369lib.registry_tests import sample_entry, sample_registry

DOCUMENT = '[R2]\nkind = "document"\ncite = "[a](b)"\nread = 2026-12-31\nnote = "N."\n'
FLASH = (
    f'[R9]\nkind = "dump"\nconsole = "testboard"\npart = "flash"\nsha1 = "{"a" * 40}"\n'
)
ON_DIE = FLASH.replace("R9", "R10").replace('"flash"', '"on_die_rom"')
ON_DIE = ON_DIE.replace("a" * 40, "b" * 40)
RUN = '[R11]\nkind = "run"\ndate = 2026-12-30\nprogram = "`x`"\nshows = "y"\n'


class SourcesTests(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        write_samples(self.root)
        docs = self.root / "docs"
        docs.mkdir()
        text = registry.format_registry(sample_registry([sample_entry(soc="vt369")]))
        (docs / "consoles.json").write_text(text, encoding="utf-8")
        for name, key in sources.PAGES.items():
            block = "\n".join(doctable.markers("hwref/sources.toml", key))
            (docs / name).write_text(f"# Page\n\n{block}\n", encoding="utf-8")

    def write(self, *parts: str) -> None:
        text = "schema_version = 1\n" + "".join(parts)
        (self.root / "hwref" / sources.SOURCE).write_text(text, encoding="utf-8")

    def page(self, name: str) -> str:
        return (self.root / "docs" / name).read_text(encoding="utf-8")

    def test_no_file_means_no_outputs(self) -> None:
        self.assertEqual(sources.load(self.root), ({}, []))
        self.assertEqual(sources.render(self.root), ({}, []))

    def test_pages(self) -> None:
        self.write(RUN, ON_DIE, FLASH, DOCUMENT)
        self.assertEqual(list(sources.load(self.root)[0]), ["R2", "R9", "R10", "R11"])
        hwgen.generate_outputs(self.root)
        self.assertEqual(hwgen.check_outputs(self.root), [])
        self.assertIn(
            "**R2.** [a](b), read 2026-12-31.\nN.\n", self.page("references.md")
        )
        self.assertIn("| R11 | 2026-12-30 | `x` | y |", self.page("runs.md"))

    def test_dumps_take_size_and_soc_from_the_registry(self) -> None:
        self.write(RUN, ON_DIE, FLASH, DOCUMENT)
        dumps = sources.reference_dumps(self.root)
        self.assertEqual(
            {r: d["bytes"] for r, d in dumps.items()}, {"R9": 4 << 20, "R10": 4096}
        )
        self.assertEqual(dumps["R9"]["console"]["soc"], "vt369")

    def test_stale_pages_fail(self) -> None:
        self.write(RUN, FLASH, DOCUMENT)
        hwgen.generate_outputs(self.root)
        for name in sources.PAGES:
            with self.subTest(name=name):
                good = self.page(name)
                path = self.root / "docs" / name
                path.write_text(good.replace("R", "Q"), encoding="utf-8")
                self.assertIn("stale", hwgen.check_outputs(self.root)[0])
                path.write_text("# No markers\n", encoding="utf-8")
                self.assertIn("one pair", hwgen.check_outputs(self.root)[0])
                path.write_text(good, encoding="utf-8")

    def test_refusals(self) -> None:
        cases = {
            "unexpected key 'X1'": RUN.replace("R11", "X1"),
            "kind must be one of": RUN.replace('"run"', '"rumour"'),
            "missing shows": RUN.replace('shows = "y"\n', ""),
            "unexpected key 'oops'": RUN + "oops = 1\n",
            "date must be a date": RUN.replace("2026-12-30", '"yesterday"'),
            "sha1 must be 40": FLASH.replace("a" * 40, "A" * 40),
            "part must be one of": FLASH.replace('"flash"', '"sd_card"'),
            "no console 'other'": FLASH.replace("testboard", "other"),
            "same sha1 as R9": FLASH + ON_DIE.replace("b" * 40, "a" * 40),
            "failed to parse": RUN + RUN,  # TOML refuses a reused number
        }
        for want, text in cases.items():
            with self.subTest(want=want):
                self.write(text)
                self.assertIn(want, "\n".join(hwgen.check_outputs(self.root)))
                if "sha1" in text:
                    with self.assertRaisesRegex(ValueError, "invalid sources"):
                        sources.reference_dumps(self.root)
        (self.root / "docs/consoles.json").unlink()
        self.write(FLASH)
        self.assertIn("console registry", hwgen.check_outputs(self.root)[0])


if __name__ == "__main__":
    unittest.main()
