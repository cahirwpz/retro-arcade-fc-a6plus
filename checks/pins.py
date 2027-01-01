#!/usr/bin/env python3
"""Check that every external input of the environment is pinned.

Usage: pins.py [FILE...]

Prints `file:line: pins: detail` for each violation and exits 1 if any.
Without FILE it checks setup/Makefile, setup/install/*.sh and
requirements.txt. In a Makefile or shell script, a URL is pinned when a
40-hex commit or a 64-hex SHA-256 is in it, or follows it in the same
logical line or the next, such as `sha256=` after `url=`. In
requirements.txt, every requirement uses `==`.
"""

import argparse
import re
import sys
from pathlib import Path
from typing import NamedTuple

URL_RE = re.compile(r"https?://\S+")
COMMIT_RE = re.compile(r"\b[0-9a-f]{40}\b")
SHA256_RE = re.compile(r"\b[0-9a-f]{64}\b")


class LogicalLine(NamedTuple):
    line: int  # its first line's number
    text: str  # its lines, joined at the backslashes


def variables(text: str) -> list[LogicalLine]:
    """Each logical line: backslash lines joined."""
    out: list[LogicalLine] = []
    start, parts = 0, list[str]()
    for number, line in enumerate(text.split("\n"), 1):
        if not parts:
            start = number
        parts.append(line.rstrip("\\"))
        if not line.endswith("\\"):
            out.append(LogicalLine(start, " ".join(parts)))
            parts = []
    return out


def check_script(path: Path) -> list[str]:
    """Check a Makefile or a shell script."""
    errors = []
    lines = [
        x
        for x in variables(path.read_text(encoding="utf-8"))
        if x.text.strip() and not x.text.lstrip().startswith("#")
    ]
    for i, (line, text) in enumerate(lines):
        after = lines[i + 1].text if i + 1 < len(lines) else ""
        near = f"{text} {after}"
        for url in URL_RE.findall(text):
            if not (COMMIT_RE.search(near) or SHA256_RE.search(near)):
                errors.append(f"{path}:{line}: pins: {url}: no commit or SHA-256")
    return errors


def check_requirements(path: Path) -> list[str]:
    errors = []
    for line, text in enumerate(path.read_text(encoding="utf-8").split("\n"), 1):
        requirement = text.split("#")[0].strip()
        if requirement and "==" not in requirement:
            errors.append(f"{path}:{line}: pins: {requirement}: not pinned with ==")
    return errors


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("paths", nargs="*", type=Path)
    args = parser.parse_args(argv)
    errors = []
    default = [Path("setup/Makefile"), *sorted(Path("setup/install").glob("*.sh"))]
    for path in args.paths or [*default, Path("requirements.txt")]:
        if path.name == "requirements.txt":
            errors += check_requirements(path)
        else:
            errors += check_script(path)
    for e in errors:
        print(e)
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
