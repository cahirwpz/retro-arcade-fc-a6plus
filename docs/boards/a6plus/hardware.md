# A6Plus hardware

Concrete console overview for homebrew authors and hardware hackers.
For reusable VT369 SoC details, see [memory-map](../../memory-map.md), [cpu](../../cpu.md), [banking](../../banking.md), [vram](../../vram.md), [video](../../video.md) and [spu](../../spu.md).
Evidence labels follow [references](../../references.md#evidence).

**Table 1.** Identified A6Plus hardware

| Item | Finding | Evidence |
| --- | --- | --- |
| Product | Retro Arcade FC A6Plus, Powkiddy A6 Plus | Retail / owner |
| SoC | VT369 (4 KiB internal ROM confirmed at `$1000–$1FFF`) | Observed on hardware; R1, R3 |
| Controllers | Standard NES `$4016`/`$4017` shift registers only | Observed in dump |
| Display | [ST7789 16-bit 8080 panel](panel.md) | Strong inference; reference code |
| Storage | [8 MiB `W25Q64JV` flash](firmware.md), [TF card slot](sd-card.md) | Observed on hardware |
| Video out | Analog AV (GPIO D bit 0 detect) | Retail listing; dump; R5 |

## What works on this board

Start with a conventional NES/MMC3 program ([src](../../../src/README.md)) and boot it from `/GAMES` ([sd-card](sd-card.md)).
Verify VT369 extensions on live silicon; MAME and NintendulatorNRS do not guarantee hardware behavior.

- **Controllers:** Loader, menu and self-test poll only `$4016` and `$4017` (menu ORs bits 0 and 1).
  Zero USB host or HID code exists; button-to-bit mapping is [open](../../todo.md).
- **Audio:** Stock firmware uses only the primary NES APU (`$4000–$4015`) and holds the [SPU](../../spu.md) in reset.
  Four built-in games write VT03 second-APU ports (`$4020–$4035`), which overlap [VT DMA](../../vram.md).
- **Display and video:** Stock firmware brings up the LCD and AV-out before launching your ROM ([init](init.md)).
  All 185 built-in games use 2bpp NES mode; only the loader uses packed 4bpp sprites ([video](../../video.md)).
- **Debug and storage:** Live-verified [SDHC read/write DMA](sd-card.md#sdhc-sector-dma-from-homebrew) and dump-derived debug [UART](../../uart.md) TX.

## Silicon ID and board notes

The MAME driver (`a6plus`, R1) selects the VT369 SoC model.
The reference dump rules out VT02, VT03, VT09 and VT32.
It drives LCDC, direct NTRAM/CGRAM, hardware UART, SD/MMC and SPI XIP DMA.

Live probing dumped the 4 KiB on-die ROM from `$1000–$1FFF` (Fletcher-16 `0x0B86`), confirming VT369 silicon.
Its `$1800` half holds the [boot ROM](boot.md#stage-0-on-die-boot-rom) and `$1000` holds the [SPU ROM](../../spu-rom.md).

An anti-clone I²C IC (`$E0/$E1`) sits on Port B bits 6–7 ([regs/vt_gpio.inc](../../../src/inc/regs/vt_gpio.inc); verified on hardware).
Regs `$08`/`$09` return `"MCS"`/`"DYS"`, and reg `$C1` loads 60 bytes of 6502 I/O wrappers to `$0106–$0141`.
For specimen LCD and flash comparisons, see [panel](panel.md) and [firmware](firmware.md).
