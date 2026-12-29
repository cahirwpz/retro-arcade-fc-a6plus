# Homebrew

This directory contains original 6502 code for a first loader experiment.
It is not a VT369 SDK.

## Build

Run `source ./activate` once to build pinned `ca65` and `ld65` in `.venv`.
The first test lives in `src/hello/`. Run from the root:

```sh
make
make verify-rom
```

The linker puts code and vectors in the fixed MMC3 PRG bank.
The test draws a stable black-and-white checkerboard.
It disables sound, mapper IRQs, sprites and NMI.

The image uses legacy iNES, mapper 4, 32 KiB PRG and 32 KiB CHR ROM.
It has horizontal mirroring and no trainer or battery.

## Run

Test the ROM in a standard NES emulator first. Then use the
[card injector](../tools/README.md#rom-injection) on a spare image.
Check the reference slot in [sd-card](../docs/sd-card.md).

A successful NES emulation does not prove A6 Plus compatibility.
The stock loader and VT LCD setup are still hardware validation tasks.
