# Firmware hardware initialization

This page maps what the stock firmware initializes and what launched games inherit.
All roles come from static disassembly of the reference [firmware](firmware.md).
None are confirmed on the live console yet.

## Two-stage ownership

The stock firmware acts as a bare-metal BIOS and launcher, not a resident OS.
Two independent 6502 programs run in sequence via `VT_BASE` (`$4161:$4160`):

- **Stage 1 (`bank_3c`–`3f`, `VT_BASE=$0000`):** Compiled C (`cc65`) TF-card loader.
  It runs on cold reset and when launching an SD game.
- **Stage 2 (`bank_7e`–`7f`, `VT_BASE=$0040`):** Assembly stock menu.
  It handles retail navigation, I²C stubs, A+B self-test and built-in launches.

**Table 1.** Hardware bring-up by firmware stage (observed in reference dump)

| Subsystem | Stage | Key registers | Responsibility |
| --- | --- | --- | --- |
| CPU and RAM | 1 and 2 | `$0100–$0105`, `$3000–$3FFF` | Silence PPU/APU/IRQs, zero RAM/NTRAM, set NMI/IRQ stubs |
| SoC mode | 1 and 2 | `$4100–$410B`, `$411C`, `$4160–$4169` | Unlock VT36x mode, set 512 KiB window and clocks |
| LCD and LCDC | 1 and 2 | `$2040–$2049`, `$4144–$41EB`, `$41BA` | Init [ST7789](panel.md), switch pin-mux to LCDC, enable backlight |
| Analog AV-out | 1 and 2 | `$4153` bit 0, `$4120` bit 4 | Sample AV-detect pin once at boot and route output |
| I²C chip | 2 only | `$4148`, `$414B` | Load 60-byte menu stubs from `$E0/$E1` reg `$C1` |
| SD/MMC host | 1 only | `$4213`, `$4310–$4347`, `$2030` | Init 4-bit SD bus and read-only [DMA](sd-card.md) |
| SPI NOR | 1 (RAM) | `$411F`, `$4214`, `$4300–$4363` | Suspend XIP, erase/program flash, re-enter [XIP](boot.md) |
| Debug UART | 1 only | `$4144/$4155`, `$4198–$419D` | Start TX-only [UART](debug.md#uart-debug-log) on Port A bit 7 |
| Pad and APU | 1 and 2 | `$4000–$4017` | Poll `$4016`/`$4017` pads; use primary [APU](hardware.md) only |

## Interrupts

Both stages route NMI (`$FFFA`) to `$0100` and IRQ (`$FFFE`) to `$0103`.
Both disable APU frame IRQs (`$4017=$C0`) and ignore DMC IRQs.

The firmware uses only OneBus scanline IRQs (`$4101–$4104`), never MMC3 `$C000–$E001`.
Stage 1 (`bank_3f:$FEB8`) chains mid-frame splits to swap CHR banks `$2012–$2018`.
All VT36x peripherals (UART, SD/MMC, DMA, SPI NOR, GPIO, I²C) are strictly polled.

## Game launch handoff

Before jumping to a game, the RAM launcher stub resets the console state.
It disables VT36x graphics and DMA extensions (`$2010`, `$2051`, `$4034`, `$412D`).
It then sets the game's mapper window, clears RAM and runs `JMP ($FFFC)`.

SD launches also set CHR bases by ROM size ([video](video.md#leaving-an-extended-mode)).

- **Inherited:** Active ST7789 display, LCDC scanout, backlight, AV routing,
  SPI XIP and live UART.
- **Owned by the game:** Full 6502 control, standard NES/MMC3 registers and
  optional VT36x extensions.
- **Not provided:** No OS hooks, menu-return hotkey, SD/AV hot-plug polling or
  SD save writes.
