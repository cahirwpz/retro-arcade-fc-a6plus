# Hardware

This page identifies the console for hardware hackers and homebrew authors.
Evidence labels follow [references](references.md#evidence).

**Table 1.** Identified hardware

| Item | Finding | Evidence |
| --- | --- | --- |
| Product | Retro Arcade FC A6Plus, Powkiddy A6 Plus | Retail / owner |
| SoC | VT369 (4 KiB internal ROM confirmed at `$1000–$1FFF`) | Observed on hardware; R1, R3 |
| CPU | 6502-compatible code in reference firmware | Strong inference; R1 |
| Controllers | NES/Famicom `$4016`/`$4017` shift registers | Observed in dump |
| Display | [Panel and interface](panel.md) | Observed; reference code |
| Storage | [Flash](firmware.md), [TF card](sd-card.md) | Reference dump; owner slot |
| Video out | Analog AV (GPIO D bit 0 detect) | Retail listing; dump; R5 |

The MAME driver identifies the set as `a6plus`. It selects the VT36x
configuration and the VT369 SoC model (R1).

The reference dump rules out VT02, VT03, VT09 and VT32.
It uses VT368/VT369 peripherals absent from older chips.

These include LCDC (`$2040–$2049`), 4 KiB RAM (`$3000–$3FFF`) and
RGB555 palettes (`$5000`/`$5200`).
It also drives hardware UART (`$4198–$419D`), SD/MMC and SPI XIP DMA (`$4300–$4363`).

The VT369 4 KiB internal ROM maps to `$1000–$1FFF` on the main CPU (R3).
It also maps to `$4000–$4FFF` on the sound CPU for audio code (R3).
Live probing confirmed this ROM on the owner's console (Fletcher-16 `0x0B86`).

Vectors at `$1000` (`$45E0`, `$40AE`) target `$4000–$4FFF` on the sound CPU.
Vectors at `$1FFA–$1FFF` read `$1F19`, `$1800` and `$1F18` (observed on hardware).

## Observed VT36x extensions

- **Graphics:** The loader UI uses packed 4bpp tiles in `$3400–$39FF`
  with RGB555 palettes at `$5000`/`$5200` (`$2010=$80`). All 185 built-in
  games run in 2bpp NES mode; no 8bpp mode appears in the dump.
- **DMA:** Loader and menu pair `$4024` (source low byte) with `$4034`
  and `$4014`. They use it for OAM and bulk VRAM transfers.
- **Audio:** System firmware uses only the primary NES APU (`$4000–$4015`).
  The VT369 sound CPU is unused. Four built-in games write VT03 second-APU
  ports (`$4020–$4035`), which overlap `$4024` DMA.
- **Controllers:** Loader, menu and self-test poll only `$4016` and `$4017`
  (menu ORs bits 0 and 1). Zero USB host or HID code exists.

The owner's console has a TF slot and runs its internal menu. The
LCD connector and damage were observed on 2026-12-29. No local PCB
trace map or chip photograph is committed.

## Development implications

The first target is a conventional NES program (see [homebrew](../src/README.md)).
Test the stock loader before using VT-specific graphics or audio modes.
MAME and other emulators model useful behavior, not a hardware guarantee.
