# Direct VRAM access and bulk DMA

How to update nametables, palettes and OAM faster than standard NES `PPUADDR`/`PPUDATA` loops.
Register definitions live in [vt_dma.toml](../hwref/regs/vt_dma.toml) and [vt_video.toml](../hwref/regs/vt_video.toml).

## Direct CPU-mapped PPU windows

VT369 maps PPU memory into CPU space so normal indexed stores update it directly:

- **NTRAM (`VT_WIN_NTRAM` ↔ `PPU_NTRAM`):** Random-access 2 KiB nametable window, obeying active mirroring.
  It can also hold packed 4bpp sprite tiles (`$3400–$39FF`); see [sprites](sprites.md).
- **RGB555 CGRAM (`VT_WIN_CGRAM` ↔ `PPU_CGRAM`):** Direct writes to 512 little-endian RGB555 entries with `VT_VID2_EXT` set.
  Write `VT_EXT_VID2` before loading colours ([why](video.md#palettes-rgb555)).
- **512-byte OAM (`VT_WIN_OAM`):** Random-access OAM window for 64 or 128 sprites (`observed`, [R27]).

## Bulk VRAM and OAM DMA

VT DMA extends `OAMDMA` to copy 16–256 bytes from any CPU address, including unaligned offsets.
In `VT_DMA_VRAM` mode, bytes stream into `PPUDATA` from `PPUADDR`, stepping by 1 or 32 (`PPUCTRL`).

1. Set `VT_DMA_EXT` to `VT_DMA_EXT_VRAM`; `$00` ignores `VT_DMA_SRC_LO` ([R27]).
2. Write the target `PPUADDR` and desired `PPUCTRL` increment.
3. Write `VT_DMA_CTRL` with target mode, transfer length and source bits 7–4.
4. Write `VT_DMA_SRC_LO` **after** `VT_DMA_CTRL`, because `VT_DMA_CTRL` reloads source bits 7–4.
5. Write the source high byte to `OAMDMA` to start the transfer.
6. For more pages, write the next high byte to `OAMDMA`.
   `VT_DMA_SRC_LO` stays latched and the target keeps advancing ([R16], [R27]).
7. Clear `VT_DMA_CTRL`, `VT_DMA_SRC_LO` and `VT_DMA_EXT` back to `$00` when done.

```asm
; Copy 256 bytes from src_buf to PPU $2000 (+1 increment)
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    lda #$20
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #(VT_DMA_VRAM | VT_DMA_LEN_256 | (<src_buf & $F0))
    sta VT_DMA_CTRL          ; write VT_DMA_CTRL before VT_DMA_SRC_LO
    lda #<src_buf
    sta VT_DMA_SRC_LO
    lda #>src_buf
    sta OAMDMA               ; triggers transfer
    lda #$00
    sta VT_DMA_CTRL
    sta VT_DMA_SRC_LO
    sta VT_DMA_EXT
```

For 512-byte extended sprite OAM uploads, see [sprites](sprites.md#uploading-512-byte-planar-oam).

## NTSC palette DMA

VT03 shifts palette DMA to `$3F00` by one byte in NTSC mode (MAME [R1], NintendulatorNRS [R14]).
Firmware dumps ([R16], [R18], [R19]) avoid it unless both `VT_REGION_PAL` and `VT_REGION_50HZ` are set.
The workaround starts DMA at `$3F01` and writes the first byte manually.

The A6Plus reports NTSC but does not shift `$3F00` DMA, so it needs no workaround ([R27]).
Neither does DMA to `$3C00` or `$3E00` ([R27]).

## Caveats

- `VT_WIN_NTRAM` and `VT_WIN_CGRAM_BG` read and write ([R27]), unlike the write-only CGRAM in [R14].
  PPU `$3C00` reads return the same bytes, buffered like VRAM.
- `VT_WIN_CGRAM_SPR` and PPU `$3E00` read back the background half, even with `VT_VID2_EXT` set ([R27]).
  Writes do reach the sprite palette ([R27]); keep a RAM copy to read it.
- PPU `$3F00` and `OAMDATA` reads do not return what was written ([R27]); keep RAM copies.
- VRAM DMA of 16–256 bytes works, also unaligned, across pages and in steps of 32 ([R27]).
  `VT_DMA_LEN_2`, `VT_DMA_LEN_4` and `VT_DMA_LEN_8` copy 256 bytes.
- With `VT_DMA_EXT_GAME`, as other dumps set ([R19]–[R21]), VRAM DMA cannot read `VT_WRAM` ([R27]).
  It copies leftover bus data instead; `VT_RAM` and `PRG_ROM` sources work.
- OAM DMA of 128 and 256 bytes works, also unaligned ([R27]).
  The next DMA continues where the last one stopped.
- Legacy VT03 second-APU ports (`$4020–$4035`) overlap `VT_DMA_SRC_LO` and `VT_DMA_CTRL`; keep them untouched during DMA.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R27]: ../hwref/sources.toml "A6Plus console runs"
