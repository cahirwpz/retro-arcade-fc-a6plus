# Video data formats

Hardware-ready binary layouts for tiles, nametables, RGB555 palettes and OAM—everything an asset converter must emit.
See [video-modes](video-modes.md) for the full list of video modes and register recipes, and [vt_video.toml](../hwref/regs/vt_video.toml) for bitfields.

## Tile and sprite pixel formats

Extended modes fetch chunky linear pixels instead of NES 2bpp planar tiles ([NESdev pattern tables]).
`VT_TILE_BASE0–1` (BG) and `VT_TILE_BASE2–3` (sprites) address flash in **8 KiB banks** from `VT_BASE`.

Pad tile sheets to 8 KiB boundaries.
Large sprites (`16×8`, `8×16`, `16×16`) store continuous row-major pixels, not 8×8 subtiles.

```text
Format             Size (W x H)   Bytes/tile   Row layout (top-to-bottom, left-to-right)
2bpp planar (NES)   8 x 8          16 B        8 B plane 0, then 8 B plane 1
Packed 4bpp         8 x 8          32 B        4 B/row: byte = (right_px << 4) | left_px
Packed 4bpp        16 x 8 / 8 x 16 64 B        8 B/row (16x8) or 4 B/row (8x16)
Packed 4bpp        16 x 16        128 B        16 rows x 8 B/row (2 px/byte)
Packed 8bpp         8 x 8          64 B        8 B/row: 1 byte/px (0..255)
Packed 8bpp        16 x 8 / 8 x 16 128 B       16 B/row (16x8) or 8 B/row (8x16)
Packed 8bpp        16 x 16        256 B        16 rows x 16 B/row (R21; R14 caps at 8x16)
```

```python
def pack_4bpp(pixels, width, height):  # pixels[y][x] in 0..15 (0 = transparent)
    out = bytearray()
    for y in range(height):
        for x in range(0, width, 2):
            out.append((pixels[y][x] & 0x0F) | ((pixels[y][x + 1] & 0x0F) << 4))
    return bytes(out)

def pack_8bpp(pixels, width, height):  # pixels[y][x] in 0..255 (0 = transparent)
    return bytes(pixels[y][x] & 0xFF for y in range(height) for x in range(width))
```

In all packed modes, colour index `0` is transparent (BG entry `0` is the backdrop).
`VT_SPR_TILE_SRC = $01` reads 32-byte 4bpp sprite tiles from NTRAM (`$3400–$39FF`, up to 48 tiles).
Keep BG off under horizontal mirroring because `$3400` aliases nametable 0.

## Background nametables

BG tilemaps come in three entry widths:

- **8-bit (`VT_VID0_BG_1K` set):** Standard 960-byte NES nametable (`32×30`, tiles `0..255`) plus 64-byte attribute table.
- **10-bit (`VT_VID0_BG_1K` clear):** Same 960-byte nametable; each 2-bit attribute supplies tile bits `9..8` (`240in1ar`, [R19]).
- **16-bit (`VT_NT_FORMAT` bit 0 set):** 2 KiB nametable of `32×30` little-endian 16-bit tile indices (`36pcase`, [R20]).

[Raster splits](irq.md) can rewrite `VT_TILE_BASE0` mid-frame to exceed one bank's tile count.

## Palettes (RGB555)

Every colour is a 16-bit little-endian RGB555 word (`0_RRRRR_GGGGG_BBBBB`):

```python
def pack_rgb555(r5, g5, b5):  # 5-bit channels 0..31 -> (lo, hi)
    w = ((r5 & 0x1F) << 10) | ((g5 & 0x1F) << 5) | (b5 & 0x1F)
    return w & 0xFF, (w >> 8) & 0xFF
```

- **Linear 512-entry (`VT_VID2_EXT` set):** 256 BG words (`VT_WIN_CGRAM_BG`, PPU `$3C00`) + 256 sprite words (`VT_WIN_CGRAM_SPR`, PPU `$3E00`).
  Set `VT_EXT_VID2` before loading, or both halves alias in NintendulatorNRS ([R14]).
- **Split 128-entry (`VT_VID2_EXT` clear, `VT_PPU_COLCOMP` set):** Works in 2bpp NES mode.
  Store 128 low bytes at `PPU_SPLIT_PAL_LO` and 128 high bytes at `PPU_SPLIT_PAL_HI`.

## Sprite OAM tables

Standard mode uses interleaved 256-byte NES OAM (`64 × [Y, tile, attr, X]`; [NESdev OAM]).
With `VT_VID1_SPR_128` and `VT_VID2_NEW_SPR`, OAM becomes four 128-byte planar arrays (`512 B`):

```text
512-byte planar shadow OAM (128 sprites, index i = 0..127):
  +$000 + i : Y position
  +$080 + i : Tile index bits 7..0
  +$100 + i : Attr byte -> [7:6] V/H flip (or Y8/X8 if VT_VID1_SPR_NEG)
                           [5]   palette bit 2 (R1, R14)
                           [4:2] VT_SPR_TILE_HI (tile bits 10..8)
                           [1:0] 4bpp subpalette bits 1..0
  +$180 + i : X position
```

## Caveats

- Extended formats come from [reference dumps](references.md#reference-dumps) ([R19], [R20]), MAME ([R1]) and NintendulatorNRS ([R14]).
  Live silicon checks remain [open](todo.md).
- Split-palette encoding differs across emulators (RGB555 in [R14]; 12-bit VT03 in [R1]).
- For direct VRAM windows and bulk DMA, see [vram](vram.md).

[NESdev OAM]: https://www.nesdev.org/wiki/PPU_OAM "NESdev Wiki: PPU OAM"
[NESdev pattern tables]: https://www.nesdev.org/wiki/PPU_pattern_tables "NESdev Wiki: PPU pattern tables"
[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
