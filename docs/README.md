# Documentation guide

Notes on the A6Plus hardware, reference flash dump and homebrew path.
Check [evidence labels](references.md#evidence) before trusting any claim
on live hardware.

## Start here

Pick the path that matches your goal:

- **New here:** [hardware](hardware.md), then [todo](todo.md) for open tasks.
- **Probing and recovery:** [debug](debug.md), [panel](panel.md), then
  [firmware](firmware.md).
- **Working with dumps or cards:** [firmware](firmware.md), [boot](boot.md),
  [sd-card](sd-card.md), then the [disassembly map](../disasm/README.md).
- **Writing homebrew:** [src](../src/README.md), [memory-map](memory-map.md),
  [video](video.md), [init](init.md), [spu](spu.md), [sd-card](sd-card.md) and
  [tools](../tools/README.md).

## All documents

Each fact has one owner page below. Other pages link to it.

**Table 1.** Hardware, flash and recovery documents

| Page | Why should I read this? |
| --- | --- |
| [hardware.md](hardware.md) | Identify the VT369 SoC, storage and AV output |
| [memory-map.md](memory-map.md) | Check VT369 main CPU and PPU address spaces and evidence |
| [video.md](video.md) | Set packed 4bpp/8bpp tiles, RGB555 palettes and 128-sprite modes |
| [spu.md](spu.md) | Program the VT3xx sound CPU: memory map, opcodes and MMIO |
| [spu-rom.md](spu-rom.md) | Use the stock ADPCM and synth driver in the SPU ROM |
| [panel.md](panel.md) | Check the LCD controller, 8080 bus and replacement candidates |
| [debug.md](debug.md) | Tap the TX-only debug UART and recover a bricked SPI flash |
| [firmware.md](firmware.md) | Check the reference dump fingerprint and physical flash map |

**Table 2.** Boot, storage and reference documents

| Page | Why should I read this? |
| --- | --- |
| [boot.md](boot.md) | Trace on-die `$1800` boot ROM, SPI NOR loader, `"GAMETABL"` and `SDSYSTEM.BIN` |
| [init.md](init.md) | See which firmware stage brings up each peripheral and game handoff |
| [sd-card.md](sd-card.md) | Check card layout, `/GAMES` browser, header rules and safe injection |
| [todo.md](todo.md) | Find the next open hardware measurement or test |
| [references.md](references.md) | Check provenance and evidence labels for all claims |
