# Extended video modes

How to lay out tiles, palettes and 128-sprite OAM beyond 2bpp NES PPU rendering.
Register definitions live in [vt_video.toml](../hwref/regs/vt_video.toml); known register combinations live in [video-modes](video-modes.md).

## Tile layout and addressing

Unlike NES planar 2bpp tiles, VT369 extended modes fetch chunky linear pixels from ROM.
`VT_TILE_BASE0–3` set separate BG and sprite bases in 8 KiB banks from `VT_BASE`.
`VT_VID2_TILEBASE` enables those bases; clearing it falls back to `VT_CHR_BANK0` and `VT_CHR_BANK2`.

```text
Packed 4bpp (8x8 = 32 B, 4 B/row)      Packed 8bpp (8x8 = 64 B, 8 B/row)
byte: [ hi nibble | lo nibble ]        byte: [  8-bit colour index  ]
      [ right px  |  left px  ]              (0 = transparent)
```

- **Packed 4bpp (8×8):** 32 bytes per tile; colour 0 is transparent in each 16-colour subpalette.
- **Packed 8bpp (8×8):** 64 bytes per tile, indexing all 256 colours directly (colour 0 transparent).
- **Large sprites (`VT_VID1_SPR_W16`/`H16`):** Both bits form one size field: `8×8`, `16×8`, `8×16` or `16×16`.
- **NTRAM sprites:** `VT_SPR_TILE_SRC` fetches 32-byte 4bpp sprite tiles from NTRAM (`$3400–$39FF`).
  Keep BG off (`PPUMASK=$10`) under horizontal mirroring because `$3400` aliases nametable 0.

Background tile indices come in three widths:

- **8 bits:** `VT_VID0_BG_1K` set; attribute bits do not extend the tile index.
- **10 bits:** `VT_VID0_BG_1K` clear; the 2-bit attribute supplies tile bits 9–8 (`240in1ar` dump, [R19]).
- **16 bits:** `VT_NT_FORMAT` bit 0 set; nametables hold 2 KiB of little-endian words (`36pcase`, [R20]).

[Raster splits](irq.md) can rewrite `VT_TILE_BASE0` mid-frame to display more unique tiles.

## Palettes

RGB555 entries are 16-bit little-endian words (bits 14–10 red, 9–5 green, 4–0 blue):

- **Linear 512-entry (`VT_VID2_EXT` set):** `VT_WIN_CGRAM_BG` and `VT_WIN_CGRAM_SPR` hold 256 colours each.
  Write `VT_EXT_VID2` before loading them, or both halves alias in NintendulatorNRS ([R14]).
  DMA to PPU `$3C00` and `$3E00` loads the same colours (reference dumps [R19]–[R21]).
- **Split 128-entry (`VT_VID2_EXT` clear, `VT_PPU_COLCOMP` set):** Works even in 2bpp NES mode.
  `PPU_SPLIT_PAL_LO` holds low bytes and `PPU_SPLIT_PAL_HI` holds high bytes.

## 128-sprite planar OAM

`VT_VID1_SPR_128` and `VT_VID2_NEW_SPR` replace interleaved 256-byte OAM with four 128-byte planar arrays:

```text
Shadow OAM (512 bytes, 128 sprites):
  +$000..+$07F : Y[0..127]
  +$080..+$0FF : Tile[0..127]
  +$100..+$17F : Attr[0..127]  (VT_VID1_SPR_NEG: b7 = Y8, b6 = X8)
  +$180..+$1FF : X[0..127]
```

Write `VT_EXT_VID1` and `VT_EXT_VID2`, clear `VT_SPR_HIGH` and `OAMADDR`, then run two back-to-back `OAMDMA` writes.

## Leaving an extended mode

Blank the PPU, clear `VT_PPU_MODE1`, `VT_EXT_VID1`, `VT_EXT_VID2` and `VT_SPR_TILE_SRC`, then write `VT_VID0_NES` to `VT_EXT_VID0`.
Restore `VT_CHR_OUTER` and `VT_CHR_MASK` for standard CHR placement ([banking](banking.md)).

## Caveats

- Extended video roles come from [reference dumps](references.md#reference-dumps) ([R19], [R20]), MAME ([R1]) and NintendulatorNRS ([R14]).
  Live silicon checks remain [open](todo.md).
- Split-palette colour format differs across emulators (RGB555 in [R14]; VT03 12-bit in [R1]).
- [R1] and [R14] also trigger a 512-byte OAM copy on writes to `VT_SPR_DMA_HI` ([open](todo.md)).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
