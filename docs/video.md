# Video modes, palettes and pixel packing

Global VT369 video modes, RGB555 palettes and shared chunky pixel formats.
See [backgrounds](backgrounds.md) for BG nametables and [sprites](sprites.md) for sprite sizes and 128-sprite OAM.
Register bitfields live in [vt_video.toml](../hwref/regs/vt_video.toml).

## Available video modes

Four registers (`VT_PPU_MODE1`, `VT_EXT_VID0–2`) control global depth, palette layout and OAM mode:

**Table 1.** VT369 video modes available to homebrew

| Mode | BG layer | Sprite layer | Palette | Evidence |
| --- | --- | --- | --- | --- |
| 2bpp NES | 2bpp planar (CHR) | 64 × 2bpp planar | 2C02 NES | `observed` |
| 2bpp + RGB555 split | 2bpp planar (CHR) | 64 × 2bpp planar | 128 split RGB555 | `observed` ([R27]) |
| 4bpp NTRAM sprites | Off, or 4bpp in NTRAM | 64 or 128 × 4bpp in NTRAM | 512 linear RGB555 | `observed` ([R27]) |
| Packed 4bpp ROM | 4bpp chunky (ROM) | 64 or 128 × 4bpp | 512 linear RGB555 | `dump` ([R19], [R20]) |
| Packed 8bpp + 4bpp spr | 8bpp chunky (ROM) | 128 × 4bpp planar | 512 linear RGB555 | `dump` ([R20]) |
| Packed 8bpp full | 8bpp chunky (ROM) | 64 or 128 × 8bpp | 512 linear RGB555 | `dump` ([R19], [R21]) |
| High-res 8bpp | `16×16` 8bpp (`512×480`) | 64 or 128 × 8bpp | 512 linear RGB555 | `observed` BG ([R27]) |
| Legacy VT03 | 4bpp planar | 64 × 4bpp planar (8 px) | 128 split | `observed` ([R27]) |

BG depth, sprite depth, nametable width and sprite size mix freely once `VT_VID2_EXT` is set.

## Shared chunky pixel packing

Extended modes replace NES 2bpp bitplanes ([NESdev pattern tables]) with linear chunky rows.
Pad ROM tile sheets to **8 KiB banks** (`VT_TILE_BASE0–3`).
Colour index `0` is always transparent (BG entry `0` is the backdrop).

```python
# Flash byte offset for any packed BG or sprite tile
flash_addr = (vt_base + tile_base) * 0x2000 + tile_index * (width * height * bpp // 8)

def pack_4bpp(pixels, width, height):  # pixels[y][x] in 0..15 -> low nibble left
    out = bytearray()
    for y in range(height):
        for x in range(0, width, 2):
            out.append((pixels[y][x] & 0x0F) | ((pixels[y][x + 1] & 0x0F) << 4))
    return bytes(out)

def pack_8bpp(pixels, width, height):  # pixels[y][x] in 0..255 -> 1 byte/pixel
    return bytes(pixels[y][x] & 0xFF for y in range(height) for x in range(width))
```

## Palettes (RGB555)

Every colour is a 16-bit little-endian RGB555 word (`0_RRRRR_GGGGG_BBBBB`):

```python
def pack_rgb555(r5, g5, b5):  # 5-bit channels 0..31 -> (lo, hi)
    w = ((r5 & 0x1F) << 10) | ((g5 & 0x1F) << 5) | (b5 & 0x1F)
    return w & 0xFF, (w >> 8) & 0xFF
```

- **Linear 512-entry (`VT_VID2_EXT` set):** 256 BG words (`VT_WIN_CGRAM_BG`, PPU `$3C00`) + 256 sprite words (`VT_WIN_CGRAM_SPR`, PPU `$3E00`).
  Write `VT_EXT_VID2` before loading colours, or both halves alias in NintendulatorNRS ([R14]).
  On the A6Plus, a sprite colour written too early leaves the BG half alone ([R27]).
- **Split 128-entry (`VT_VID2_EXT` clear, `VT_PPU_COLCOMP` set):** Works in 2bpp NES mode.
  Write 128 low bytes to `PPU_SPLIT_PAL_LO` and 128 high bytes to `PPU_SPLIT_PAL_HI`.

## Mode recipes

```asm
; --- 2bpp NES + 128-entry split RGB555 palette (R16) ---
    lda #VT_PPU_COLCOMP                       ; $80
    sta VT_PPU_MODE1
    lda #VT_VID0_NES                          ; $88
    sta VT_EXT_VID0
    lda #$00
    sta VT_EXT_VID1
    sta VT_EXT_VID2

; --- 8bpp BG (10-bit tiles) + 128 planar 8bpp sprites (R19) ---
;     (4bpp sprites: swap VT_VID0_SPR_8BPP -> VT_VID0_SPR_4BPP, R20)
;     (8-bit BG: OR VT_VID0_BG_1K; 16x16 sprites: OR VT_VID1_SPR_W16 | H16)
    lda #$9E                                  ; R19; $80 only for 8x8 4bpp sprites (R20)
    sta VT_PPU_MODE1
    lda #(VT_VID0_BG_8BPP | VT_VID0_SPR_8BPP) ; $22
    sta VT_EXT_VID0
    lda #(VT_VID1_SPR_128 | VT_VID1_SPR_NEG)  ; $09
    sta VT_EXT_VID1
    lda #(VT_VID2_EXT | VT_VID2_NEW_SPR | VT_VID2_BIT1 | VT_VID2_TILEBASE) ; $0F
    sta VT_EXT_VID2                           ; set before loading CGRAM or OAM

; --- Return to plain 2bpp NES mode ---
    lda #$00
    sta PPUMASK                               ; blank PPU first
    sta VT_PPU_MODE1
    sta VT_EXT_VID1
    sta VT_EXT_VID2
    sta VT_SPR_TILE_SRC
    lda #VT_VID0_NES                          ; $88; then restore VT_CHR_OUTER/MASK
    sta VT_EXT_VID0
```

## Caveats

- Other modes come from [reference dumps](references.md#reference-dumps) ([R19]–[R21]), MAME ([R1]) and [R14].
  4bpp and 8bpp BG from ROM are `observed` ([R27]).
- The split palette is RGB555 ([R27]); VT18 [R13] and [R1] use 12-bit YUV instead.
- The VT03 setting `VT_PPU_MODE1 = $85` leaves sprites 8 pixels wide ([R27]).
- `VT_VID2_BIT1`, `VT_VID2_BIT4` and `VT_VID0_BIT6` change no picture in tests ([R27]).
  `VT_VID2_BIT4` mutes the APU in [R14] but not on silicon ([R27]).
- For VT03 graphics, set `VT_PPU_MODE1 = $86` and clear `VT_EXT_VID2` ([R27]).
  Tiles take 32 bytes: bitplanes 0–1, then 2–3. Colours with plane 2 or 3 set start at entry 32.

[NESdev pattern tables]: https://www.nesdev.org/wiki/PPU_pattern_tables "NESdev Wiki: PPU pattern tables"
[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R27]: ../hwref/sources.toml "A6Plus console runs"
