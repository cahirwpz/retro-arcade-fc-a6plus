"""Generated blocks in Markdown pages, kept between a pair of marker comments."""

from __future__ import annotations


def markers(source: str, key: str) -> tuple[str, str]:
    """The lines that enclose the block `key` generated from file `source`."""
    where = f"generated from {source}: {key} -->"
    return f"<!-- begin {where}", f"<!-- end {where}"


def replace(text: str, page: str, source: str, key: str, block: str) -> str:
    """Put a block between its markers; raise ValueError unless page has one pair."""
    begin, end = markers(source, key)
    if text.count(begin) != 1 or text.count(end) != 1:
        raise ValueError(f"{page}: needs one pair of {key} markers")
    head, _, rest = text.partition(begin)
    _, _, tail = rest.partition(end)
    return f"{head}{begin}\n\n{block}\n\n{end}{tail}"
