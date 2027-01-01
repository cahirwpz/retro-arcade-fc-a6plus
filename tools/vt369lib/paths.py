"""Where things are in the repository.

Functions that take another root, such as a test fixture, join it with the
directories below. Everything else starts at REPO_ROOT.
"""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]

# Below the repository root
HWREF = Path("hwref")
REGS = HWREF / "regs"
DOCS = Path("docs")
DISASM = Path("disasm")
INC = Path("src/inc")
