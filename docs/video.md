# Extended video modes

How to lay out tiles, palettes and 128-sprite OAM beyond 2bpp NES PPU rendering.
Register definitions live in [vt_video.toml](../hwref/regs/vt_video.toml) (generating [vt_video.inc](../src/inc/vt_video.inc)).
Roles come from [dumps](dumps.md), MAME (R1) and NintendulatorNRS (R14); [tester](../src/README.md) checks remain open.

Screen data in R19 and R20 decodes correctly with the 8bpp, tile-base and palette layouts below.
See [video-modes](video-modes.md) for known combinations.

## Tile layout and addressing

Unlike NES planar 2bpp tiles, VT369 extended modes fetch linear chunky pixels from ROM.
`VT_TILE_BASE0–3` set separate BG and sprite bases in 8 KiB banks from `VT_BASE`.
`VT_VID2_TILEBASE` selects those bases; clearing it falls back to `VT_CHR_BANK0`/`VT_CHR_BANK2`.

- **Packed 4bpp (8×8):** 32 bytes per tile, 4 bytes per row, two pixels per byte.
  Low nibble is left, high nibble is right; colour 0 is transparent across 16-colour subpalettes.
- **Packed 8bpp (8×8):** 64 bytes per tile, indexing all 256 colours directly (colour 0 transparent).
- **Large sprites (`VT_VID1_SPR_W16`/`H16`):** The two bits form one size field: `8×8`, `16×8`, `8×16` or `16×16`.
- **NTRAM sprites:** `VT_SPR_TILE_SRC` fetches 32-byte 4bpp sprite tiles from NTRAM (`$3400–$39FF`).
  Keep BG off (`PPUMASK=$10`) under horizontal mirroring because `$3400` aliases nametable 0.

Background tile numbers come in three widths:

- **8 bits:** `VT_VID0_BG_1K` set; attributes do not extend the tile number.
- **10 bits:** `VT_VID0_BG_1K` clear; the 2-bit attribute supplies tile bits 9–8 (R19).
- **16 bits:** `VT_NT_FORMAT` bit 0 set; each nametable is 2 KiB of little-endian words (R20).

Raster splits can move `VT_TILE_BASE0` to show more unique tiles.

## Palettes

Both RGB555 layouts store 16-bit little-endian words (R 14–10, G 9–5, B 4–0):

- **Linear 512-entry RGB555 (`VT_VID2_EXT` set):** `VT_WIN_CGRAM_BG` and `VT_WIN_CGRAM_SPR` hold 256 colours each.
  Write `VT_EXT_VID2` before loading them, or both halves alias in R14.
  DMA to PPU `$3C00` and `$3E00` loads the same colours (R19–R21).
- **Split 128-entry RGB555 (`VT_VID2_EXT` clear, `VT_PPU_COLCOMP` set):** Works even in 2bpp NES mode.
  `PPU_SPLIT_PAL_LO` holds low bytes; `PPU_SPLIT_PAL_HI` holds high bytes.
  Dumps confirm the byte split, not the format (RGB555 in R14; VT03 12-bit in R1).

## 128-sprite planar OAM

`VT_VID1_SPR_128` and `VT_VID2_NEW_SPR` replace interleaved 256-byte OAM with 512 planar bytes.
Shadow OAM uses four 128-byte arrays: Y (`+$000`), tile (`+$080`), attributes (`+$100`) and X (`+$180`).
`VT_VID1_SPR_NEG` turns attribute bit 7 into Y bit 8 and bit 6 into X bit 8.

Write `VT_EXT_VID1` and `VT_EXT_VID2` before uploading.
Clear `VT_SPR_HIGH` and `OAMADDR`, then upload with two `OAMDMA` writes in a row.
R1 and R14 also start a 512-byte copy on a `VT_SPR_DMA_HI` write.

## Leaving an extended mode

Blank the PPU, clear `VT_PPU_MODE1`, `VT_EXT_VID1`, `VT_EXT_VID2` and `VT_SPR_TILE_SRC`, and set `VT_EXT_VID0` to `VT_VID0_NES`.
Restore `VT_CHR_OUTER` and `VT_CHR_MASK` to place CHR after PRG ([banking](banking.md); `$00`/`$24` for 32 KiB each).
For direct NTRAM/CGRAM writes and bulk VRAM DMA, see [vram](vram.md).
