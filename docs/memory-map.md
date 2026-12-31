# CPU and PPU memory map

Address maps for the VT369 main CPU and PPU on the A6Plus.
See [spu](spu.md) for the sound CPU map and [hardware](hardware.md) for
subsystem notes.
Evidence labels follow [references](references.md#evidence).

## Main CPU memory map

**Table 1.** VT369 main CPU address space (`$0000–$FFFF`)

| Range | Role | Evidence |
| --- | --- | --- |
| `$0000–$07FF` | 2 KiB internal RAM | Observed on hardware |
| `$0800–$0FFF` | 2 KiB extra RAM (loader flasher, handoff) | Observed on hardware |
| `$1000–$1FFF` | 4 KiB [on-die ROM](boot.md#stage-0-on-die-boot-rom) (SPU + boot) | Observed on hardware |
| `$2000–$2007` | RP2C02-compatible PPU registers | Observed on hardware |
| `$2008–$207F` | VT PPU, CHR banking, [LCDC](panel.md) (`$2040–$2049`) | Dump; LCDC live |
| `$3000–$3FFF` | Direct mirror of PPU `$2000–$2FFF` (NTRAM) | Dump; R1, R3, R14 |
| `$4000–$401F` | RP2A03 APU, OAM DMA (`$4014`), pads | Observed on hardware |
| `$4020–$403F` | VT DMA (`$4024`/`$4034`); 2nd APU removed | Dump; R3 |
| `$4100–$41FF` | OneBus banking, GPIO, OTP, I²C, UART | Observed on hardware |
| `$4200–$43FF` | [SD/MMC DMA](sd-card.md) (`$4310–$4347`), SPI NOR (`$4300–$4363`) | Observed on hardware |
| `$4800–$4FFF` | 2 KiB shared [SPU RAM](spu.md); loader keeps `/GAMES` names here | Dump; R1, R3, R14 |
| `$5000–$53FF` | Direct mirror of PPU `$3C00–$3FFF` (RGB555) | Dump (`$5000`/`$5200`); R3 |
| `$6000–$7FFF` | 8 KiB WRAM; ROM switch (`$4112`/`$411C` b6) had no effect | Observed on hardware |
| `$8000–$FFFF` | 4×8 KiB PRG-ROM; writes fwd MMC3 (`$410B` b3=0) | Observed on hardware |

Individual register equates live in [src/inc/regs/](../src/inc/regs/vt_sys.inc).
Note four A6Plus differences from external VT docs (R1, R3, R13):

- `$4200–$43FF` hosts live-verified SD/MMC and SPI NOR controllers.
  It is absent from R3, and firmware also writes `$2008`.
- `bank_7f` writes `$4112=$3B` and `$411C=$A1/$21` (`CPU5M` b7, `EXT2421EN` b5).
  VT369 also repurposed VT18's `$4112`, `$411F` and `$4120–$412A` (R13).
- The tester measured 3× speed with `CPU5M`.
  `$411C` bit 6 showed no `$6000` ROM (R1); stock code never sets it.
- Flash and stock SD games confirm `$4000–$4013` and `$4119` (`AND #$18`, R3).
  Neither holds VT369-native games or hits for `$2011`, `$4105`, `$411D–$411E`,
  `$4130–$4137` ALU or `$4201`.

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

All 185 built-in games and our homebrew run in 2bpp NES mode.
Only `bank_3e` draws in an extended mode; [video](video.md) lists the settings.
Unconfirmed mirrors live in [todo](todo.md).
