# Direct VRAM access and bulk DMA

How to update nametables, palettes and OAM faster than standard NES `PPUADDR`/`PPUDATA` loops.
Register definitions live in [vt_dma.toml](../hwref/regs/vt_dma.toml) and [vt_video.toml](../hwref/regs/vt_video.toml).
Generated `ca65` headers live in [vt_dma.inc](../src/inc/vt_dma.inc) and [vt_video.inc](../src/inc/vt_video.inc).

## Direct CPU-mapped PPU windows

VT369 exposes PPU memory directly in CPU space so code can use normal indexed stores:

- **NTRAM (`VT_WIN_NTRAM` ↔ `PPU_NTRAM`):** Random-access 2 KiB nametable reads/writes, obeying active mirroring.
  It can also hold packed 4bpp sprite tiles (`$3400–$39FF`); see [video](video.md).
- **RGB555 CGRAM (`VT_WIN_CGRAM` ↔ `PPU_CGRAM`):** Direct writes to 512 little-endian RGB555 entries (`VT_VID2_EXT` set).
  Set `VT_EXT_VID2` before writing, or both halves alias in R14.
  Whether the window reads back on silicon is [open](todo.md).
- **512-byte OAM (`VT_WIN_OAM`):** Write-only direct OAM window in R14; unconfirmed on [silicon](todo.md).

Live console verification of the first two via [tester](../src/README.md) (test 1) is open.

## Bulk VRAM and OAM DMA

VT DMA extends `OAMDMA` to transfer 2–256 bytes from any CPU address (including non-page-aligned offsets).
In `VT_DMA_VRAM` mode, bytes stream to `PPUDATA` from `PPUADDR`, stepping by 1 or 32 (`PPUCTRL`).

Follow the order that R16 and `test_dma.s` use:

1. Set `VT_DMA_EXT` to `VT_DMA_EXT_VRAM`; R19–R21 use `VT_DMA_EXT_GAME` for both VRAM and OAM.
2. Set the target `PPUADDR` and desired `PPUCTRL` increment.
3. Write `VT_DMA_CTRL` with mode, transfer length and source bits 7–4.
4. Write `VT_DMA_SRC_LO` **after** `VT_DMA_CTRL`, which reloads source bits 7–4.
5. Write the source high byte to `OAMDMA` to start the transfer.
6. For more data, write the next page to `OAMDMA`; the target address keeps advancing (R19–R21).
7. Clear `VT_DMA_CTRL`, `VT_DMA_SRC_LO` and `VT_DMA_EXT` back to `$00` when done.

For 512-byte extended sprite OAM uploads, see [video](video.md#128-sprite-planar-oam).

## NTSC palette DMA

VT03 shifts palette DMA to `$3F00` by one byte in NTSC mode (R1, R14).
Firmware avoids it unless `VT_REGION_PAL` and `VT_REGION_50HZ` are both set (R16, R18, R19).
It starts at `$3F01` and writes the missing byte by hand.

Whether VT369 still has the bug is [open](todo.md).
DMA to `$3C00` and `$3E00` needs no workaround in R19–R21.

## Caveats

Bulk VRAM DMA comes from dumps, R1 and R14; console test 4 is [open](todo.md).
Legacy VT03 second-APU ports (`$4020–$4035`) overlap `VT_DMA_SRC_LO` and `VT_DMA_CTRL`; keep them untouched during DMA.
