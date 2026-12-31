# Homebrew

This directory holds original 6502 ROMs for the A6Plus VT369 console.
It is not a VT369 SDK.

## Layout and build

Run `source ./activate` once to build pinned `ca65` and `ld65` in `.venv`.
Shared headers live in `src/inc/` and shared console code in `src/lib/`.

The MIT-0 Base Seven font lives in `src/assets/`.
Register addresses in `src/inc/regs/` are shared with `da65`.

Each subdirectory has its own `Makefile` using `src/mk/rom.mk`.
Build from the repo root or inside any ROM directory:

```sh
make
make dumper
make tester
make card
make verify-rom
```

Both ROMs use legacy iNES, mapper 4, 32 KiB PRG and 32 KiB CHR.
They use horizontal mirroring and no trainer or battery.

## ROMs

- **`dumper/` (`build/dumper.nes`):** Probes `$1000–$1FFF`, SPI NOR and
  I²C `$E0/$E1`, then dumps `/MASKROM.BIN`.
  Press `START` to blank the LCD (`PPUMASK=$00`) and dump verified 8 MiB
  `/FLASH.BIN`.
- **`tester/` (`build/tester.nes`):** Joypad-driven VT369 feature tester.
  Tests `$3000/$5000` mirrors, `$411C`/`$4112`/`$4119`, ALU and `$4024/$4034` DMA.
  Also tests [extended video](../docs/video.md), APU2 and SPU boot.

## Multi-ROM SD card image

`make card` runs [mkcard.py](../tools/mkcard.py) to build `build/card.img`.
It packs both ROMs as content-hashed `/GAMES/DMPxxxx.NES` and
`/GAMES/TSTxxxx.NES` to bust the `GAMETABL` flash cache.
`/MASKROM.BIN` and `/FLASH.BIN` slots and `A6PCFG01` LBAs are stamped
automatically for `dumper.nes`.

## Run

Test ROMs in a standard NES emulator first.
With optional `mame` (`sudo apt install mame`), run `make smoke-nes`
to capture screenshots under `build/snap/`.

A standard NES emulator only checks the menus.
MAME 0.285 (`a6plus`) lacks the `$5000` mirror, `$2051` tiles and `$3000` mirroring.
It also swaps two SPU opcodes, so test 8 shows `PHX` as `00`.

Then flash `build/card.img` to a spare card, or use the
[card injector](../tools/README.md#rom-injection) on a spare image.
Live VT369 hardware verified FAT16 `/GAMES` boot, mask ROM dumping and
8 MiB SPI NOR dumping.
The LCD stays solid while `PPUMASK=$00` avoids SD write DMA bus contention.
