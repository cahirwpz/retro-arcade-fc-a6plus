# GB-50 hardware

Board overview for the GB-50 Retro Station Pocket System (`gb50_150`, MAME [R1], GB-50 dump [R18]).
For reusable VT369 SoC details, see [memory-map](../../memory-map.md), [cpu](../../cpu.md), [banking](../../banking.md), [vram](../../vram.md), [video](../../video.md) and [spu](../../spu.md).
All findings below come from flash disassembly (`dump` evidence); live board verification is open.

**Table 1.** Identified GB-50 hardware (`dump`, [R18])

| Item | Finding | Evidence |
| --- | --- | --- |
| Product | GB-50 Retro Station Pocket System (`gb50_150`) | `dump` |
| SoC | VT369-class (PCB marked `"389"`; firmware prints `"VT369"`) | `dump` |
| Storage | [16 MiB QSPI `W25Q128JV` flash](firmware.md) (unswapped opcodes), `/GAMES` TF slot | `dump` |
| Debug serial | Debug [UART](../../uart.md) TX (`$057B`; banner says `115200 8N1`) | `dump` |

## What works on this board

GB-50 shares the same VRT `cc65` SD-loader lineage as [A6Plus](../a6plus/hardware.md):

- **Shared VT369 stack:** Firmware drives `CPU5M`, [OneBus], `VT_BASE`, SPU, VRAM DMA, LCDC, SDHC and UART.
- **Flash layout and loader:** Physical flash partitions, UART banner and `/GAMES/SDSYSTEM.BIN` hazard live in [firmware](firmware.md).
- **Disassembly maps:** Starter banks live in [disasm/gb50_150](../../../disasm/README.md).

[OneBus]: https://www.nesdev.org/wiki/NES_2.0_Mapper_256 "NESdev Wiki: NES 2.0 Mapper 256 (OneBus)"
[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R18]: ../../../hwref/sources.toml "GB-50 reference flash dump"
