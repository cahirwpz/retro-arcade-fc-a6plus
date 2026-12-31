# GB-50 hardware overview

Board profile for the GB-50 Retro Station Pocket System (`gb50_150`, MAME R1).
For reusable VT369 SoC details, see [memory-map](../../memory-map.md), [cpu](../../cpu.md), [banking](../../banking.md), [vram](../../vram.md), [video](../../video.md) and [spu](../../spu.md).
All findings below come from reference flash disassembly; live board verification is open.

## Board summary

**Table 1.** GB-50 board components (reference dump, R1)

| Subsystem | Observed detail | Evidence |
| --- | --- | --- |
| SoC | VT369-class (PCB marked `"389"`; firmware prints `"VT369"`) | Reference dump |
| SPI NOR | 16 MiB QSPI `W25Q128JV` (unswapped opcodes) | Reference dump |
| Removable storage | SD/TF card slot (`/GAMES`, FAT16/32) | Reference dump |
| Debug serial | Debug [UART](../../uart.md) TX (`$057B`; banner says `115200 8N1`) | Reference dump |

## Flash layout

The 16 MiB factory image splits cleanly into OS/loader, built-in data and SD staging:

**Table 2.** GB-50 16 MiB flash map (reference dump)

| File range | Size | Role |
| --- | --- | --- |
| `0x000000–0x0FFFFF` | 1 MiB | Cold-boot bank (`bank_3f`) and SD loader (`bank_44–47`) |
| `0x100000–0x7AFFFF` | 6848 KiB | Built-in menu assets and bundled ROM space |
| `0x7B0000–0x7DFFFF` | 192 KiB | Blank `0xFF` gap |
| `0x7E0000–0x80FFFF` | 192 KiB | Trailing metadata / reserved blocks |
| `0x810000–0xFFFFFF` | 8128 KiB | Blank `0xFF` SD-card staging window (`0x800000` base, R1) |

## Relationship to A6Plus

GB-50 shares the same VRT cc65 SD-loader lineage as [A6Plus](../a6plus/hardware.md):

- **Shared VT369 stack:** Firmware drives `CPU5M`, OneBus, `VT_BASE`, SPU, VRAM DMA, LCDC, SDHC and UART.
- **Same UART divider:** `bank_46:uart_init` writes `$057B` and prints `VT369 SDCARD TEST V1.4` and `COM 115200bps,DataBits:8,Stopbits:1`.
- **Same updater hazard:** The loader reads `/GAMES/SDSYSTEM.BIN`. Back up flash and see [recovery](../../recovery.md) first.
- **Disassembly maps:** Starter banks live in [disasm/gb50_150](../../../disasm/README.md) (`vt369 disasm --board gb50_150 --list`).
