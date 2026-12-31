# Homebrew

This directory contains original 6502 code for a first loader experiment.
It is not a VT369 SDK.

## Build

Run `source ./activate` once to build pinned `ca65` and `ld65` in `.venv`.
Shared 6502 rules live in `src/mk/rom.mk`; hardware headers live in `src/inc/`.
Register addresses in `src/inc/regs/` are shared with `da65`.

Each ROM lives under `src/roms/` (`hello/`, `dumper/`) with its own `rom.mk`.
Run from the root:

```sh
make
make hello
make dumper
make verify-rom
make dumper-card
```

Both ROMs use legacy iNES, mapper 4, 32 KiB PRG and 32 KiB CHR.
They use horizontal mirroring and no trainer or battery.

`dumper.nes` uses the MIT-0 Base Seven font (`src/roms/dumper/assets/`).
On boot it probes `$1000–$1FFF`, SPI NOR and I²C `$E0/$E1`, then dumps
`/MASKROM.BIN`.
Press `START` to blank the LCD (`PPUMASK=$00`) and dump verified 8 MiB
`/FLASH.BIN`.

## Dumper card image

`make dumper-card` runs `src/roms/dumper/mkcard.py` to build `build/dumper-card.img`.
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

Live VT369 hardware verified FAT16 `/GAMES` boot, mask ROM dumping and
8 MiB SPI NOR dumping.
The LCD stays solid while `PPUMASK=$00` avoids SD write DMA bus contention.
