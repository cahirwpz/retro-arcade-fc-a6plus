"""Modules shared by the commands in tools/ and by checks/. None imports a command."""

from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
