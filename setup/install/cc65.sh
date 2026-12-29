#!/bin/bash
# Build cc65 and copy ca65, ld65, ar65, da65 and od65 to .venv/bin. The
# source is a pinned master commit, as the last tag (V2.19) is from 2020. The
# fetch is shallow, partial and sparse: src/ and the top-level files, which
# `make bin` needs to build the tools without the C library. Git checks the
# files against the commit, and the tools report it as their version.

repo=https://github.com/cc65/cc65.git
commit=eebf54af545f4ae52f8489a2f6d4d5f93e7942d2

# shellcheck source=setup/lib.sh
. setup/lib.sh
logged cc65 "building cc65"
src=setup/build/src/cc65
fresh "$src"
git -C "$src" init -q
git -C "$src" sparse-checkout set src
git -C "$src" fetch -q --depth 1 --filter=blob:none "$repo" "$commit"
git -C "$src" checkout -q FETCH_HEAD
make -C "$src" bin
cp "$src"/bin/ld65 "$src"/bin/ar65 "$src"/bin/da65 "$src"/bin/od65 "$src"/bin/ca65 .venv/bin/
