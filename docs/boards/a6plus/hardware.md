# A6Plus hardware

Concrete console overview for homebrew authors and hardware hackers.
For reusable VT369 SoC details, see [memory-map](../../memory-map.md), [cpu](../../cpu.md), [banking](../../banking.md), [vram](../../vram.md), [video](../../video.md) and [spu](../../spu.md).
Evidence labels follow [references](../../references.md#evidence).

**Table 1.** Identified A6Plus hardware

| Item | Finding | Evidence |
| --- | --- | --- |
| Product | Retro Arcade FC A6Plus, Powkiddy A6 Plus | `observed` |
| SoC | VT369 (`VT_ONDIE_ROM` confirmed; MAME [R1], NESdev [R3]) | `observed` |
| Controllers | Standard NES `JOY1`/`JOY2_FRAME` shift registers only | `dump` |
| Display | [ST7789 16-bit 8080 panel](panel.md) (reference code) | `unconfirmed` |
| Storage | [8 MiB `W25Q64JV` flash](firmware.md), [TF card slot](sd-card.md) | `observed` |
| Video out | Analog AV (GPIO D bit 0 detect; retail listing [R5]) | `dump` |

## What works on this board

Boot [OneBus] (NES 2.0 mapper 256), [NROM] or [MMC3] ROMs from `/GAMES` ([sd-card](sd-card.md)).
OneBus targets VT369 emulators and silicon; NROM and MMC3 also run in plain NES emulators.
Verify VT369 extensions on live silicon; emulators do not guarantee real hardware behavior.

- **Controllers:** Loader, menu and self-test poll only `JOY1` and `JOY2_FRAME` (menu ORs bits 0 and 1).
  No USB or HID code exists.
- **Buttons (`observed`, [R27]):** B, R and Y send `BUTTON_A`; A and X send `BUTTON_B`.
  L sends both; the D-pad, Select and Start match.
- **Audio:** Stock firmware uses only the primary NES APU and holds the [SPU](../../spu.md) in reset.
  Four built-in games write VT03 second-APU ports (`$4020–$4035`), which are silent ([R27]).
- **Display and video:** Stock firmware initializes the LCD and AV-out before launching your ROM ([init](init.md)).
  All 185 built-in games use 2bpp NES mode; only the loader uses packed 4bpp sprites ([sprites](../../sprites.md)).
- **Debug and storage:** Live-verified [SDHC read/write DMA](../../sd-dma.md) and dump-derived debug [UART](../../uart.md) TX.

## Flash speed limits

These probably come from the board's SPI flash, not the VT369 (strong inference).

- **ROM sprites fail in 128-sprite mode (`observed`, [R27]):** Every tested size and depth loses data.
  Store 4bpp tiles in NTRAM, as the stock loader does in 64-sprite mode ([sprites](../../sprites.md)).
- **`VT_XIP_BUS_CPU2X` hangs the console (`observed`, [R27]):** Leave it clear.
  The register sequence of [36pcase](../36pcase/hardware.md) ([R20]) hangs too, even from RAM.

Flash seems to deliver one word per two sprite fetches, losing every second word.
A `16×16` 4bpp line shows words `old, 0, 0, 2`, where `old` comes from the previous sprite.

`VT_XIP_BUS_BIT1`, `VT_CPU_5MHZ` and `VT_CPU_EXT2421` make no difference.

## Silicon ID and board notes

MAME (`a6plus`, [R1]) selects the VT369 SoC model.
The A6Plus reference dump ([R16]) rules out VT02, VT03, VT09 and VT32.
It drives LCDC, direct NTRAM/CGRAM, hardware UART, SD/MMC and SPI XIP DMA.

Live probing dumped the 4 KiB `VT_ONDIE_ROM` (Fletcher-16 `0x0B86`, [R17]), confirming VT369 silicon.
It holds the [boot ROM](../../boot-rom.md) and the [SPU ROM](../../spu-rom.md).

An anti-clone I²C IC (`$E0/$E1`) sits on Port B bits 6–7 ([vt_gpio.toml](../../../hwref/regs/vt_gpio.toml); `observed`).
Registers `$08`/`$09` return `"MCS"`/`"DYS"`, and `$C1` loads 60 bytes of 6502 I/O wrappers to `$0106–$0141`.
For specimen LCD and flash comparisons, see [panel](panel.md) and [firmware](firmware.md).

[MMC3]: https://www.nesdev.org/wiki/MMC3 "NESdev Wiki: MMC3"
[NROM]: https://www.nesdev.org/wiki/NROM "NESdev Wiki: NROM"
[OneBus]: https://www.nesdev.org/wiki/NES_2.0_Mapper_256 "NESdev Wiki: NES 2.0 Mapper 256 (OneBus)"
[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R3]: ../../../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R5]: ../../../hwref/sources.toml "A6 Plus retail listing"
[R16]: ../../../hwref/sources.toml "A6Plus reference flash dump"
[R17]: ../../../hwref/sources.toml "A6Plus on-die ROM dump"
[R20]: ../../../hwref/sources.toml "36pcase reference flash dump"
[R27]: ../../../hwref/sources.toml "A6Plus console runs"
