#!/usr/bin/env python3
"""Check Markdown documents against length and readability limits.

Ported from cramula's tools/cogload.py.

Usage: cogload.py FILE.md|DIR...

Prints `file:line: rule: detail` for each violation and exits 1 if any.
A directory stands for every `.md` file below it. Code blocks do not count;
a code span counts as one word.

Limits per file (DEFAULT); PROFILES change them by path, and 0 means no limit:
  sentence-words   words per sentence
  block-sentences  sentences per paragraph or list item
  list-items       items per list, per nesting level
  list-depth       nested list levels
  file-words       words per file, prose and table cells together
  cell-words       words per table cell
  table-rows       body rows per table
  table-cols       columns per table
  fk-grade         Flesch-Kincaid grade of the file's prose
  version-words    words per changelog version entry
  version-items    top-level list items per changelog version entry
  item-sentences   sentences per list item of a changelog version entry

Every table needs a header row with text in at least one cell (rule
table-header): GitHub renders an empty header row as a blank bar. The
paragraph right above it is its caption, `**Table N.** text`, with N
counting the file's tables from 1 (rule table-caption).

A changelog version entry runs from a `## [x.y.z]` heading to the next `##`
heading. Paths in SKIP are not checked.
"""

import argparse
import re
import sys
from dataclasses import dataclass
from pathlib import Path

from markdown_it.token import Token
from mdtools import heading_level, line_of, plain, read

ROOT = Path(__file__).resolve().parent.parent

DEFAULT: dict[str, float] = {
    "sentence-words": 16,
    "block-sentences": 3,
    "list-items": 7,
    "list-depth": 2,
    "file-words": 450,
    "cell-words": 15,
    "table-rows": 15,
    "table-cols": 6,
    "fk-grade": 12.0,
    "version-words": 0,
    "version-items": 0,
    "item-sentences": 0,
}

# Not checked: license texts quoted verbatim.
SKIP: set[str] = set()


@dataclass(frozen=True)
class Profile:
    prefix: str  # a path relative to ROOT
    limits: dict[str, float]  # overriding DEFAULT


# First matching path prefix wins.
PROFILES: list[Profile] = [
    # One page that every contributor reads, so its rules stay together.
    Profile("AGENTS.md", {"file-words": 500}),
    # Append-only; each version entry has its own limits.
    Profile(
        "CHANGELOG.md",
        {
            "file-words": 0,
            "version-words": 60,
            "version-items": 4,
            "item-sentences": 2,
        },
    ),
]

# FK grade is noisy on small samples.
FK_MIN_WORDS = 50

ABBREVIATIONS = ["e.g.", "i.e.", "vs.", "etc.", "cf.", "approx.", "no."]

WORD_RE = re.compile(r"[^\W_]", re.UNICODE)
VERSION_RE = re.compile(r"\[[^\]]+\]")
CAPTION_RE = re.compile(r"\*\*Table (\d+)\.\*\* \S")


def relative(path: Path) -> str:
    try:
        return path.resolve().relative_to(ROOT).as_posix()
    except ValueError:
        return path.as_posix()


def limits_for(rel: str) -> dict[str, float]:
    limits = dict(DEFAULT)
    for profile in PROFILES:
        if rel.startswith(profile.prefix):
            limits.update(profile.limits)
            break
    return limits


def words(text: str) -> list[str]:
    return [w for w in text.split() if WORD_RE.search(w)]


def sentences(text: str) -> list[str]:
    for abbr in ABBREVIATIONS:
        text = text.replace(abbr, abbr.replace(".", "\0"))
    parts = re.split(r"(?<=[.!?])\s+", text)
    return [p for p in (s.replace("\0", ".") for s in parts) if words(p)]


def syllables(word: str) -> int:
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w or word.isupper():
        return 1
    n = len(re.findall(r"[aeiouy]+", w))
    if w.endswith("e") and not w.endswith("le") and n > 1:
        n -= 1
    return max(n, 1)


class Checker:
    def __init__(self, rel: str, limits: dict[str, float]) -> None:
        self.rel = rel
        self.lim = limits
        self.errors: list[str] = []
        self.file_words = 0
        self.prose = [0, 0, 0]  # words, sentences, syllables
        self.lists: list[list[int]] = []  # [item count, first line] per open list
        self.items: list[list[int]] = []  # [sentence count, line] per open item
        self.table: list[int] | None = None  # [rows, cols, line, header words]
        self.tables = 0
        self.version: list[int] | None = None  # [words, items, line] of the entry

    def over(self, line: int, rule: str, value: float) -> None:
        limit = self.lim[rule]
        if limit and value > limit:
            self.errors.append(f"{self.rel}:{line}: {rule}: {value} > {limit}")

    def heading(self, token: Token, text: str) -> None:
        if heading_level(token) == 2:
            self.close_version()
            if VERSION_RE.match(text) and self.lim["version-words"]:
                self.version = [0, 0, line_of(token)]

    def close_version(self) -> None:
        if self.version:
            n_words, n_items, line = self.version
            self.over(line, "version-words", n_words)
            self.over(line, "version-items", n_items)
        self.version = None

    def count(self, n: int) -> None:
        self.file_words += n
        if self.version:
            self.version[0] += n

    def block(self, line: int, text: str) -> None:
        sents = sentences(text)
        self.over(line, "block-sentences", len(sents))
        for s in sents:
            sw = words(s)
            limit = self.lim["sentence-words"]
            if limit and len(sw) > limit:
                self.errors.append(
                    f"{self.rel}:{line}: sentence-words: {len(sw)} > {limit}: {s[:50]}…"
                )
            self.prose[0] += len(sw)
            self.prose[2] += sum(syllables(x) for x in sw)
        self.prose[1] += len(sents)
        if self.items:
            self.items[-1][0] += len(sents)

    def run(self, tokens: list[Token]) -> list[str]:
        for i, token in enumerate(tokens):
            kind = token.type
            if kind in ("bullet_list_open", "ordered_list_open"):
                self.lists.append([0, line_of(token)])
                self.over(line_of(token), "list-depth", len(self.lists))
            elif kind in ("bullet_list_close", "ordered_list_close"):
                count, first = self.lists.pop()
                self.over(first, "list-items", count)
            elif kind == "list_item_open":
                self.lists[-1][0] += 1
                self.items.append([0, line_of(token)])
                if self.version and len(self.lists) == 1:
                    self.version[1] += 1
            elif kind == "list_item_close":
                count, line = self.items.pop()
                if self.version:
                    self.over(line, "item-sentences", count)
            elif kind.startswith(("table_", "tr_", "th_")):
                if kind == "table_open":
                    self.caption(tokens, i)
                self.table_token(token)
            elif kind == "inline":
                self.inline(tokens[i - 1], token)
        self.close_version()
        self.finish()
        return self.errors

    def caption(self, tokens: list[Token], i: int) -> None:
        self.tables += 1
        after_paragraph = i >= 2 and tokens[i - 1].type == "paragraph_close"
        match = CAPTION_RE.match(tokens[i - 2].content) if after_paragraph else None
        if not match or int(match[1]) != self.tables:
            self.errors.append(
                f"{self.rel}:{line_of(tokens[i])}: table-caption: "
                f"need **Table {self.tables}.** and a caption in the paragraph above"
            )

    def table_token(self, token: Token) -> None:
        kind = token.type
        if kind == "table_open":
            self.table = [0, 0, line_of(token), 0]
        elif kind == "tr_open" and self.table:
            self.table[0] += 1
        elif kind == "th_open" and self.table:
            self.table[1] += 1
        elif kind == "table_close" and self.table:
            rows, cols, line, header = self.table
            self.over(line, "table-rows", rows - 1)
            self.over(line, "table-cols", cols)
            if not header:
                self.errors.append(f"{self.rel}:{line}: table-header: empty")
            self.table = None

    def inline(self, parent: Token, token: Token) -> None:
        text = plain(token)
        n = len(words(text))
        line = line_of(token)
        if parent.type == "heading_open":
            self.heading(parent, text)
            self.count(n)
        elif parent.type in ("th_open", "td_open"):
            self.count(n)
            if self.table and parent.type == "th_open" and token.content.strip():
                self.table[3] += 1
            self.over(line, "cell-words", n)
        elif parent.type == "paragraph_open":
            self.count(n)
            self.block(line, text)

    def finish(self) -> None:
        self.over(1, "file-words", self.file_words)
        n_words, n_sents, n_syll = self.prose
        if n_words >= FK_MIN_WORDS and n_sents:
            grade = 0.39 * n_words / n_sents + 11.8 * n_syll / n_words - 15.59
            if grade > self.lim["fk-grade"]:
                self.errors.append(
                    f"{self.rel}:1: fk-grade: {grade:.1f} > {self.lim['fk-grade']}"
                )


def check(path: Path) -> list[str]:
    rel = relative(path)
    if rel in SKIP:
        return []
    return Checker(rel, limits_for(rel)).run(read(path))


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="+", type=Path)
    args = parser.parse_args(argv)
    errors = []
    for arg in args.paths:
        for path in sorted(arg.rglob("*.md")) if arg.is_dir() else [arg]:
            errors += check(path)
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
