# Direct VRAM access and bulk DMA

How to update nametables, palettes and OAM faster than standard NES `$2006`/`$2007` loops.
Register definitions live in [vt_dma.toml](../regs/vt_dma.toml) and [vt_video.toml](../regs/vt_video.toml).
Generated `ca65` headers live in [vt_dma.inc](../src/inc/vt_dma.inc) and [vt_video.inc](../src/inc/vt_video.inc).

## Direct CPU-mapped PPU windows

VT369 exposes PPU memory directly in CPU space so code can use normal indexed stores:

- **NTRAM (`$3000–$3FFF` ↔ PPU `$2000–$2FFF`):** Random-access 2 KiB nametable reads/writes, obeying active mirroring.
  Stock firmware writes packed 4bpp sprite tiles directly here (`$3400–$39FF`); see [video](video.md).
- **RGB555 CGRAM (`$5000–$53FF` ↔ PPU `$3C00–$3FFF`):** Direct writes to 512 little-endian RGB555 entries (`VT_VID2_EXT` set).
  Set `VT_EXT_VID2` before writing, or `$5200` aliases `$5000` in R14.
  Whether `$5000–$53FF` reads back on silicon is [open](todo.md).
- **512-byte OAM (`$5800–$59FF`):** Write-only direct OAM window in R14; unconfirmed on [silicon](todo.md).

Live console verification of `$3000–$3FFF` and `$5000–$53FF` via [tester](../src/README.md) (test 1) is open.

## Bulk VRAM and OAM DMA

VT DMA extends `$4014` to transfer 2–256 bytes from any CPU address (including non-page-aligned offsets).
In `VT_DMA_VRAM` mode, bytes stream to `$2007` from `PPUADDR`, stepping by 1 or 32 (`PPUCTRL`).

Follow the stock firmware order (`bank_3f:vram_dma_list`, `test_dma.s`):

1. Set `VT_DMA_EXT` (`$412D`) to `VT_DMA_EXT_VRAM` (`$02`).
2. Set the target `PPUADDR` (`$2006`) and desired `PPUCTRL` increment.
3. Write `VT_DMA_CTRL` (`$4034`) with mode, transfer length and source bits 7–4.
4. Write `VT_DMA_SRC_LO` (`$4024`) **after** `$4034`, because `$4034` reloads source bits 7–4.
5. Write the source high byte to `OAMDMA` (`$4014`) to start the transfer.
6. Clear `VT_DMA_CTRL`, `VT_DMA_SRC_LO` and `VT_DMA_EXT` back to `$00` when done.

For 512-byte extended sprite OAM uploads (`$2008` + `$4014` vs. `$4201`), see [video](video.md#128-sprite-planar-oam).

## Caveats

Bulk VRAM DMA is disassembled from firmware and modeled in R1/R14; console test 4 is [open](todo.md).
Legacy VT03 second-APU ports (`$4020–$4035`) overlap `$4024`/`$4034`; keep them untouched during DMA.
