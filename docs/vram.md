# Direct VRAM access and bulk DMA

How to update nametables, palettes and OAM faster than standard NES `PPUADDR`/`PPUDATA` loops.
Register definitions live in [vt_dma.toml](../hwref/regs/vt_dma.toml) and [vt_video.toml](../hwref/regs/vt_video.toml).

## Direct CPU-mapped PPU windows

VT369 maps PPU memory into CPU space so normal indexed stores update it directly:

- **NTRAM (`VT_WIN_NTRAM` ↔ `PPU_NTRAM`):** Random-access 2 KiB nametable window, obeying active mirroring.
  It can also hold packed 4bpp sprite tiles (`$3400–$39FF`); see [sprites](sprites.md).
- **RGB555 CGRAM (`VT_WIN_CGRAM` ↔ `PPU_CGRAM`):** Direct writes to 512 little-endian RGB555 entries with `VT_VID2_EXT` set.
  Write `VT_EXT_VID2` before loading colours, or both 256-colour halves alias in NintendulatorNRS ([R14]).
- **512-byte OAM (`VT_WIN_OAM`):** Write-only direct OAM window modeled in NintendulatorNRS ([R14]).

## Bulk VRAM and OAM DMA

VT DMA extends `OAMDMA` to copy 2–256 bytes from any CPU address, including unaligned offsets.
In `VT_DMA_VRAM` mode, bytes stream into `PPUDATA` from `PPUADDR`, stepping by 1 or 32 (`PPUCTRL`).

1. Set `VT_DMA_EXT` to `VT_DMA_EXT_VRAM` (or `VT_DMA_EXT_GAME` for both VRAM and OAM).
2. Write the target `PPUADDR` and desired `PPUCTRL` increment.
3. Write `VT_DMA_CTRL` with target mode, transfer length and source bits 7–4.
4. Write `VT_DMA_SRC_LO` **after** `VT_DMA_CTRL`, because `VT_DMA_CTRL` reloads source bits 7–4.
5. Write the source high byte to `OAMDMA` to start the transfer.
6. For more pages, write the next high byte to `OAMDMA`.
   `VT_DMA_SRC_LO` stays latched and the target keeps advancing (A6Plus [R16]).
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

DMA to extended palette addresses `$3C00` and `$3E00` needs no workaround in reference dumps ([R19]–[R21]).

## Caveats

- On the A6Plus ([R27]), `VT_WIN_NTRAM` and `VT_WIN_CGRAM_BG` read and write, unlike the write-only CGRAM in [R14].
  PPU `$3C00` reads return the same bytes, buffered like VRAM.
- `VT_WIN_CGRAM_SPR` and PPU `$3E00` read back the background half, even with `VT_VID2_EXT` set ([R27]).
  Writes do reach the sprite palette ([R27]); keep a RAM copy to read it.
- VRAM DMA of 32 and 256 bytes is `observed` ([R27]), the latter at both CPU speeds.
  OAM DMA, other lengths, `VT_WIN_OAM` and the NTSC palette quirk are [open](todo.md).
- A6Plus firmware ([R16]) sets `VT_DMA_EXT_VRAM`; other dumps ([R19]–[R21]) set `VT_DMA_EXT_GAME` once for VRAM and OAM.
- In `VT_DMA_LEN_256`, A6Plus ([R16]) crosses page boundaries from unaligned offsets (`$9540`, `$A020`).
  VT18 ([R13]) stopped shorter DMAs at `N`-byte boundaries, and dumps align 32/64/128-byte transfers.
  Align shorter source buffers to `N` bytes until silicon tests confirm otherwise.
- Legacy VT03 second-APU ports (`$4020–$4035`) overlap `VT_DMA_SRC_LO` and `VT_DMA_CTRL`; keep them untouched during DMA.
  They are silent on the A6Plus, even with their DAC on ([R27]).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R27]: ../hwref/sources.toml "A6Plus console runs"
