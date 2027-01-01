# Homebrew

This directory holds clean-room 6502 homebrew ROMs for VT369 consoles (tested on A6Plus).
It is not a VT369 SDK.

## Layout and build

Run `source ./activate` once to build pinned `ca65` and `ld65` in `.venv`.
Shared headers live in `src/inc/` and shared console code in `src/lib/`.

The MIT-0 Base Seven font lives in `src/assets/`.
Main-CPU code includes the topics it needs, such as `vt_dma.inc`; SPU code includes `spu_hw.inc`.
`make hwref` generates them from `hwref/`; `vt_spu.inc` (stock mailbox) and `console.inc` are hand-written.

Each subdirectory has its own `Makefile` using `src/mk/rom.mk`.
Build from the repo root or inside any ROM directory:

```sh
make
make dumper
make tester
make card
make verify-rom
```

The dumper uses legacy iNES, mapper 4, 32 KiB PRG and 32 KiB CHR.
The testers use one NES 2.0 VT369 header and 64 KiB PRG that includes tiles.
The [stock loader](../docs/boards/a6plus/sd-card.md#running-homebrew) reads neither mapper 256 nor the console type.

## ROMs

- **`dumper/` (`build/dumper.nes`):** Probes `VT_ONDIE_ROM`, SPI NOR and
  I²C `$E0/$E1`, then dumps `/MASKROM.BIN`.
  Press `START` to blank the LCD (`PPUMASK=$00`) and dump verified 8 MiB
  `/FLASH.BIN`.
- **`tester/`:** Four joypad-driven VT369 feature testers, one for each section of [todo](../docs/todo.md).
  They share all code except their tests. Test numbers are unique across the ROMs.

  - **`build/cpu.nes`, tests 1–4:** NTRAM and CGRAM windows, `VT_CPU_CTRL`, `VT_BANK6000`, `VT_REGION_STAT`, mul/div math and bulk DMA.
  - **`build/video.nes`, tests 5–6:** [Extended video](../docs/video.md) and sprites.
  - **`build/spu.nes`, tests 7–9:** APU2, SPU boot and the behavior the [SPU ROM](../docs/spu-rom.md) relies on.
  - **`build/hw.nes`, test 10:** Records which code each printed button sends.

  Tests 5–7 say what to expect, then ask whether you saw or heard it.

## Multi-ROM SD card image

`make card` runs [mkcard.py](../tools/mkcard.py) to build `build/card.img`.
It needs `mtools`.

ROMs get content-hashed names, such as `/GAMES/DUMxxxx.NES` and `/GAMES/CPUxxxx.NES`, to bust the `GAMETABL` flash cache.
`/MASKROM.BIN` and `/FLASH.BIN` slots and `A6PCFG01` LBAs are stamped
automatically for `dumper.nes`.

## Run

With optional `mame` (`sudo apt install mame`), run `make smoke-nes`
to capture a dumper screenshot under `build/snap/`.
Plain NES emulators cannot run the testers.

MAME 0.285 (`a6plus`) lacks `VT_WIN_CGRAM`, `VT_SPR_TILE_SRC` tiles and `VT_WIN_NTRAM` mirroring.
It also swaps two SPU opcodes, so test 8 shows `PHX` as `00`.
Its timer rate is a placeholder, so ignore the test 9 clock values.

MAME also shows a black screen while only `VT_VID2_BIT4` is set, as the launcher leaves it.
Press `START` in any tester menu to clear it.

NintendulatorNRS (R14) runs the testers on its VT369 model:

```sh
nintendulator build/cpu.nes
```

It draws tester pictures 5.2, 6.4 and 6.5 wrong; judge them on the console.
It runs legacy-header ROMs, such as the dumper, as a plain NES.
Assign the controller keys in its Input menu first.

Then flash `build/card.img` to a spare card.
Live VT369 hardware verified FAT16 `/GAMES` boot, mask ROM dumping and
8 MiB SPI NOR dumping.
The LCD stays solid while `PPUMASK=$00` avoids SD write DMA bus contention.
