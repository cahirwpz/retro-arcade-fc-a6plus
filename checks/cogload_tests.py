"""Tests for cogload.py on small Markdown samples (ported from cramula)."""

import tempfile
import textwrap
import unittest
from pathlib import Path

import cogload
from markdown_it.token import Token
from mdtools import read


def run(text: str, **limits: float) -> list[str]:
    """Rules that cogload reports on text, under DEFAULT changed by limits."""
    lim = dict(cogload.DEFAULT, **limits)
    errors = cogload.Checker("x.md", lim).run(read_text(text))
    return [e.split(": ")[1] for e in errors]


def read_text(text: str) -> list[Token]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp, "x.md")
        path.write_text(textwrap.dedent(text), encoding="utf-8")
        return read(path)


SHORT = "One short sentence."
CAPTION = "**Table 1.** A caption\n\n"


class CogloadTest(unittest.TestCase):
    def test_clean(self) -> None:
        self.assertEqual(run(f"# Title\n\n{SHORT}\n"), [])

    def test_sentence_words(self) -> None:
        self.assertEqual(run(" ".join(["word"] * 17) + "."), ["sentence-words"])
        self.assertEqual(run(" ".join(["word"] * 16) + "."), [])

    def test_code_span_is_one_word(self) -> None:
        self.assertEqual(run(" ".join(["`a b c`"] * 16) + "."), [])
        self.assertEqual(run("```\n" + "word " * 500 + "\n```\n"), [])

    def test_abbreviation_is_no_sentence_end(self) -> None:
        self.assertEqual(run("One, e.g. two. Three. Four."), [])

    def test_block_sentences(self) -> None:
        self.assertEqual(run("A. B. C. D."), ["block-sentences"])

    def test_list_items_and_depth(self) -> None:
        self.assertEqual(run("- a\n" * 8), ["list-items"])
        self.assertEqual(run("- a\n  - b\n    - c\n"), ["list-depth"])

    def test_file_words_counts_tables(self) -> None:
        table = "| a | b |\n| - | - |\n" + "| word word | word word |\n" * 10
        self.assertEqual(run(CAPTION + table, **{"file-words": 33}), ["file-words"])

    def test_table_limits(self) -> None:
        cell = " ".join(["w"] * 16)
        self.assertEqual(run(f"{CAPTION}| a |\n| - |\n| {cell} |\n"), ["cell-words"])
        rows = CAPTION + "| a |\n| - |\n" + "| x |\n" * 16
        self.assertEqual(run(rows), ["table-rows"])
        cols = CAPTION + "| a | b | c | d | e | f | g |\n" + "| - " * 7 + "|\n"
        self.assertEqual(run(cols), ["table-cols"])

    def test_table_header(self) -> None:
        self.assertEqual(
            run(CAPTION + "| | |\n| - | - |\n| a | b |\n"), ["table-header"]
        )
        self.assertEqual(run(CAPTION + "| a | |\n| - | - |\n| a | b |\n"), [])

    def test_table_caption(self) -> None:
        table = "| a |\n| - |\n| b |\n"
        self.assertEqual(run(table), ["table-caption"])
        self.assertEqual(run("Some text.\n\n" + table), ["table-caption"])
        self.assertEqual(
            run("**Table 2.** Wrong number\n\n" + table), ["table-caption"]
        )
        second = "**Table 2.** Second\n\n" + table
        self.assertEqual(run(CAPTION + table + "\n" + second), [])
        self.assertEqual(
            run(CAPTION + table + "\n" + CAPTION + table), ["table-caption"]
        )

    def test_zero_is_no_limit(self) -> None:
        text = " ".join(["word"] * 40) + "."
        self.assertEqual(run(text, **{"sentence-words": 0}), [])

    def test_only_agents_md_may_be_longer(self) -> None:
        self.assertEqual(cogload.limits_for("AGENTS.md")["file-words"], 500)
        for rel in ("README.md", "docs/AGENTS.md"):
            self.assertEqual(cogload.limits_for(rel), cogload.DEFAULT)

    def test_version_limits(self) -> None:
        lim = {"version-words": 10, "version-items": 2, "item-sentences": 1}
        long = "## [1.0]\n\n" + " ".join(["word"] * 11) + ".\n"
        self.assertEqual(run(long, **lim), ["version-words"])
        many = "## [1.0]\n\n- a\n- b\n- c\n"
        self.assertEqual(run(many, **lim), ["version-items"])
        sents = "## [1.0]\n\n- A. B.\n"
        self.assertEqual(run(sents, **lim), ["item-sentences"])

    def test_version_entry_ends_at_next_heading(self) -> None:
        lim = {"version-words": 10}
        text = "## [1.1]\n\nFive words in this entry.\n\n## [1.0]\n\nFive more.\n"
        self.assertEqual(run(text, **lim), [])

    def test_non_version_heading_has_no_entry_limits(self) -> None:
        lim = {"version-words": 2}
        self.assertEqual(run("## Contents\n\nThree plain words.\n", **lim), [])


if __name__ == "__main__":
    unittest.main()
