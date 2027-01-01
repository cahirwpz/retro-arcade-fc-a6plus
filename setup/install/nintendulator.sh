#!/bin/bash
# Install NintendulatorNRS, an emulator with a VT369 model, into
# .venv/nintendulator. It is a Windows program, run under Wine
# (setup/bin/nintendulator); it, Wine, 7z and curl are optional, and
# setup/Makefile reports them when missing. The release ships only as .7z. Its
# src.7z, the source cited as R14 in docs/references.md, is unpacked into
# .venv/nintendulator/src for local reference. 7z keeps the archive's mtimes,
# so touch marks the install as newer than its key.

url=https://symphoniae.com/nrs/NintendulatorNRS/NintendulatorNRS-202611061000.7z
sha256=8d9fd732983e5d2e43ad728d65b4bad2f2dc1f6ae80a83e99723b3991fa5a5f2

# shellcheck source=setup/lib.sh
. setup/lib.sh
logged nintendulator "installing NintendulatorNRS"
fresh setup/build/src/nintendulator
rm -rf .venv/nintendulator
fetch "$url" setup/build/src/nintendulator/nintendulator.7z "$sha256"
7z x -y -o.venv/nintendulator setup/build/src/nintendulator/nintendulator.7z
7z x -y -o.venv/nintendulator/src .venv/nintendulator/src.7z
touch .venv/nintendulator/Nintendulator.exe
