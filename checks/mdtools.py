"""Read Markdown for the checks in this directory.

Ported from cramula's tools/mdtools.py. Reading goes through markdown-it-py,
never through regular expressions:
  read(path)            the token stream of a file
  line_of(token)        the first line of a block token
  plain(inline)         the prose of an inline token; code spans become CODE
  heading_level(token)  2 for `##`, 0 for a token that is no heading
  slug(heading)         a heading's `#` anchor, as GitHub makes it
"""

import re
from pathlib import Path

from markdown_it import MarkdownIt
from markdown_it.token import Token

CODE = "CODE"  # stands in for a code span in plain()

_PARSER = MarkdownIt("commonmark").enable("table")


def read(path: Path) -> list[Token]:
    return _PARSER.parse(path.read_text(encoding="utf-8"))


def line_of(token: Token) -> int:
    """1-based first line of a block token, or 0 if it has none."""
    return token.map[0] + 1 if token.map else 0


def plain(inline: Token, code: bool = False) -> str:
    """Prose of an inline token: text and link text, code spans as CODE.
    With code=True, code spans keep their content, in backticks."""
    out = []
    for child in inline.children or []:
        if child.type == "text":
            out.append(child.content)
        elif child.type == "code_inline":
            out.append(f"`{child.content}`" if code else CODE)
        elif child.type == "image":
            out.append(child.content)
        elif child.type in ("softbreak", "hardbreak", "html_inline"):
            out.append(" ")
    return "".join(out).strip()


def heading_level(token: Token) -> int:
    if token.type != "heading_open":
        return 0
    return int(token.tag[1:])


def slug(heading: str) -> str:
    """A heading's `#` anchor, as GitHub makes it."""
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
