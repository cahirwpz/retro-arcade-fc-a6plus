#!/usr/bin/env python3
"""Check that relative Markdown links resolve.

Ported from cramula's tools/links.py.

Usage: links.py FILE.md|DIR...

Prints `file:line: link: detail` for each broken link and exits 1 if any.
A directory stands for every `.md` file below it. A link resolves when its
file exists and, for a `#anchor` into a Markdown file, the anchor names a
heading of that file. Links with a scheme (`https:`, `mailto:`) are skipped.
"""

import argparse
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import NamedTuple

from markdown_it.token import Token
from mdtools import heading_level, line_of, plain, read, slug

SCHEME_RE = re.compile(r"^[a-z][a-z0-9+.-]*:", re.IGNORECASE)


_ANCHORS: dict[Path, set[str]] = {}


def anchors(path: Path) -> set[str]:
    """Anchors of every heading in a Markdown file, as GitHub makes them."""
    cache = _ANCHORS
    if path not in cache:
        tokens = read(path)
        seen: dict[str, int] = {}
        out: set[str] = set()
        for i, token in enumerate(tokens):
            if heading_level(token):
                base = slug(plain(tokens[i + 1], code=True).replace("`", ""))
                n = seen.get(base, 0)
                seen[base] = n + 1
                out.add(base if n == 0 else f"{base}-{n}")
        cache[path] = out
    return cache[path]


class Link(NamedTuple):
    line: int
    href: str


def links(tokens: list[Token]) -> Iterator[Link]:
    """Each link in a token stream."""
    for token in tokens:
        if token.type != "inline":
            continue
        for child in token.children or []:
            if child.type == "link_open":
                yield Link(line_of(token), str(child.attrs.get("href", "")))


def check(path: Path) -> list[str]:
    errors = []
    for line, href in links(read(path)):
        if not href or SCHEME_RE.match(href):
            continue
        target, _, anchor = href.partition("#")
        dest = (path.parent / target).resolve() if target else path.resolve()
        if not dest.exists():
            errors.append(f"{path}:{line}: link: {href}: no such file")
        elif anchor and dest.suffix == ".md" and anchor not in anchors(dest):
            errors.append(f"{path}:{line}: link: {href}: no such heading")
    return errors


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
