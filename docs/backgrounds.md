# Background layer and nametables

Hardware-ready tile and tilemap formats for VT369 background layers.
See [video](video.md) for mode selection, RGB555 palettes and `pack_4bpp`/`pack_8bpp`, and [vt_video.toml](../hwref/regs/vt_video.toml) for bitfields.

## Background tile addressing

With `VT_VID2_TILEBASE` set, `VT_TILE_BASE0` and `VT_TILE_BASE1` pick the BG base in **8 KiB banks**.
Clearing `VT_VID2_TILEBASE` falls back to `VT_CHR_BANK0` / `VT_CHR_BANK2`.
BG tiles live in external flash or in [CHR-RAM](banking.md#chr-banking-and-shared-prgchr), which is bank 0 for `VT_TILE_BASE0`.

- **2bpp NES (`8×8` = 16 B):** Standard planar CHR banks ([banking](banking.md)).
- **Packed 4bpp (`8×8`, 32 B):** 256 tiles per 8 KiB bank.
  In NintendulatorNRS ([R14], `emulator`), pixels index BG colours `0..15` directly with no attribute subpalettes.
- **Packed 8bpp (`8×8` = 64 B):** 128 tiles per 8 KiB bank; pixels index 256 colours directly.
- **High-res 8bpp (`VT_VID0_HIRES`, [R27]):** `512 × 480` on the `32 × 30` grid using `16 × 16` tiles (256 B/tile).
  The A6Plus LCD loses part of the detail.

[Raster splits](irq.md) can rewrite `VT_TILE_BASE0` mid-frame to display more unique tiles across one screen.

## Nametable formats (converter spec)

Every BG tilemap covers `32 × 30` tiles (`960` entries per screen) in one of three entry widths:

- **8-bit (`VT_VID0_BG_1K` set):** Standard 960-byte NES nametable (tile indices `0..255`) plus 64-byte attribute table ([NESdev attributes]).
  Attributes select subpalettes only in 2bpp mode and never extend the tile index.
- **10-bit (`VT_VID0_BG_1K` clear, `240in1ar` [R19]):** Same 960-byte nametable holds tile bits `7..0` (`0..1023`).
  Each 2-bit attribute field supplies **tile bits `9..8`** for its `2 × 2` tile block.
- **16-bit (`VT_NT_FORMAT` b0, `36pcase` [R20]):** 2 KiB little-endian 16-bit nametable (`1920` active bytes; no attributes).
  Clear `VT_VID0_BG_1K` or [R14] ignores the high byte; `VT_VID0_HIRES` masks indices to 12 bits (`0..4095`).

```python
def pack_10bit_nametable(tiles):  # tiles[30][32] in 0..1023 (2x2 blocks share bits 9..8)
    nt = bytearray(tiles[y][x] & 0xFF for y in range(30) for x in range(32))
    attr = bytearray(64)
    for ay in range(8):
        for ax in range(8):
            val = 0
            for qy in range(2):
                for qx in range(2):
                    ty, tx = ay * 4 + qy * 2, ax * 4 + qx * 2
                    hi = (tiles[ty][tx] >> 8) & 0x03 if ty < 30 else 0
                    val |= hi << ((qy * 2 + qx) * 2)
            attr[ay * 8 + ax] = val
    return bytes(nt) + bytes(attr)  # 1024 bytes -> PPU $2000 or VT_WIN_NTRAM

def pack_16bit_nametable(tiles):  # tiles[30][32] in 0..65535 (VT_NT_FORMAT bit 0 = 1)
    out = bytearray()
    for y in range(30):
        for x in range(32):
            out += (tiles[y][x] & 0xFFFF).to_bytes(2, "little")
    return bytes(out)  # 1920 bytes -> 2 KiB nametable
```

Update nametables via `PPUADDR`/`PPUDATA`, direct `VT_WIN_NTRAM` writes or bulk VRAM DMA ([vram](vram.md)).

## Caveats

- Both wide nametable formats, high resolution and CHR-RAM tiles in all depths are `observed` ([R27]).
- With vertical mirroring, 16-bit mode keeps two separate maps, at `$2000` and `$2800` ([R20], [R27]).
  Bit 0 of `PPUCTRL` selects the map.

[NESdev attributes]: https://www.nesdev.org/wiki/PPU_attribute_tables "NESdev Wiki: PPU attribute tables"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R27]: ../hwref/sources.toml "A6Plus console runs"
