# CPU and PPU memory map

Holistic address-space layout for the VT369 main CPU and PPU beyond standard NES regions.
Individual register addresses live in `src/inc/regs/`; bit masks live in `src/inc/`.
See [spu](spu.md) for the sound CPU map; evidence labels follow [references](references.md#evidence).

## Main CPU memory map

**Table 1.** VT369 main CPU address space (`$0000–$FFFF`)

| Range | Role | Evidence |
| --- | --- | --- |
| `$0000–$07FF` | 2 KiB internal RAM | Observed on hardware |
| `$0800–$0FFF` | 2 KiB extra RAM (4 KiB total internal RAM) | Observed on hardware |
| `$1000–$1FFF` | 4 KiB [on-die ROM](boards/a6plus/boot.md#stage-0-on-die-boot-rom) (SPU + boot) | Observed on hardware |
| `$2000–$2007` | RP2C02-compatible PPU registers | Observed on hardware |
| `$2008–$207F` | VT PPU, [banking](banking.md), [LCDC](boards/a6plus/panel.md) (`$2040–$2049`) | Dump; LCDC live |
| `$3000–$3FFF` | Direct mirror of PPU `$2000–$2FFF` ([vram](vram.md)) | Dump; R1, R3, R14 |
| `$4000–$401F` | RP2A03 APU, OAM DMA (`$4014`), pads | Observed on hardware |
| `$4020–$403F` | [VT DMA](vram.md) (`$4024`/`$4034`); 2nd APU removed | Dump; R3 |
| `$4100–$41FF` | [Banking](banking.md), [CPU/mul-div](cpu.md), GPIO, I²C, [UART](uart.md) | Partial on hw; mul-div/UART open |
| `$4200–$43FF` | [SD/MMC DMA](boards/a6plus/sd-card.md) (`$4310–$4347`), SPI NOR (`$4300–$4363`) | Observed on hardware |
| `$4800–$4FFF` | 2 KiB shared [SPU RAM](spu.md) | Observed on hardware |
| `$5000–$53FF` | Direct mirror of PPU `$3C00–$3FFF` ([vram](vram.md), [video](video.md)) | Dump (`$5000`/`$5200`); R3 |
| `$6000–$7FFF` | 8 KiB WRAM (`$4112` ROM switch had no effect) | Observed on hardware |
| `$8000–$FFFF` | 4×8 KiB PRG-ROM; MMC3 writes forward ([banking](banking.md)) | Observed on hardware |

## PPU memory map

**Table 2.** VT369 PPU address space (`$0000–$5FFF`)

| Range | Role | Evidence |
| --- | --- | --- |
| `$0000–$1FFF` | CHR pattern data, planes 0–1 (all modes) | Observed on hardware (2bpp) |
| `$2000–$2FFF` | 2 KiB NTRAM (selectable mirroring; CHR-RAM option) | Observed on hardware (2bpp) |
| `$3C00–$3FFF` | VT369 RGB555 CGRAM (CPU mirror `$5000–$53FF`) | Dump (`$5000`/`$5200`); R1, R3 |
| `$3F00–$3F1F` | 2bpp CGRAM (`$3F10/$14/$18/$1C` mirror `$3F00/$04/$08/$0C`) | Observed on hardware |
| `$3F20–$3FFF` | Legacy VT03 CGRAM; split RGB555 in R14 ([video](video.md)) | Unobserved; R3, R14 |
| `$4000–$5FFF` | Legacy VT03+ 4bpp CHR planes 2–3 | Unobserved; R3 |

## Differences from VT docs and emulators

- `$4200–$43FF` hosts live-verified SD/MMC and SPI NOR controllers absent from R3.
- VT369 repurposed VT18's `$4112`, `$411F` and `$4120–$412A` (R13); stock firmware also writes `$2008`.
- `$6000–$7FFF` stayed WRAM under `$411C` bit 6 (`tester` test 2), contrary to R1 and R14.
- R14 models a write-only 512-byte OAM window at `$5800–$59FF` (unverified on silicon).
- A6Plus stock firmware never touches `$2011`, `$4105`, `$411D–$411E`, `$4130–$4137` or `$4201`.
  Unverified windows and registers live in [todo](todo.md).
