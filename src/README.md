# Homebrew

This directory contains original 6502 code for a first loader experiment.
It is not a VT369 SDK.

## Build

Run `source ./activate` once to build pinned `ca65` and `ld65` in `.venv`.
The checkerboard test lives in `src/hello/`; the probe ROM lives in `src/dumper/`.
Run from the root:

```sh
make
make verify-rom
make dumper-card
```

Both ROMs use legacy iNES, mapper 4, 32 KiB PRG and 32 KiB CHR.
They use horizontal mirroring and no trainer or battery.

`dumper.nes` uses the MIT-0 Base Seven font (`src/dumper/assets/`).
It probes `$1000–$1FFF`, SPI NOR (`$4160`/`$4161`) and read-only SD DMA (`$4340–$4347`).

## Dumper card image

`make dumper-card` runs `src/dumper/mkcard.py` to build `build/dumper-card.img`.
It creates a 32 MiB FAT16 card with `/MASKROM.BIN`, `/FLASH.BIN` and
a hashed `/GAMES/DMPxxxx.NES`.
The hashed name busts the `GAMETABL` flash cache; sentinels and LBAs
are stamped automatically.

## Run

Test the ROM in a standard NES emulator first.
With optional `mame` (`sudo apt install mame`), run `make smoke-nes`
to capture screenshots under `build/snap/`.

Then use the [card injector](../tools/README.md#rom-injection) on a spare image.
Check the reference slot in [sd-card](../docs/sd-card.md).

A successful NES emulation does not prove A6 Plus compatibility.
The stock loader and VT LCD setup are still hardware validation tasks.
