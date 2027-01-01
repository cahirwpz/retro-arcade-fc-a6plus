# Sprite layer and 128-sprite OAM

Hardware-ready sprite tile formats, large sprite sizes and 512-byte planar OAM.
See [video](video.md) for mode recipes, RGB555 palettes and `pack_4bpp`/`pack_8bpp`, and [vt_video.toml](../hwref/regs/vt_video.toml) for bitfields.

## Sprite tile addressing and sizes

With `VT_VID2_TILEBASE` set, `VT_TILE_BASE2` and `VT_TILE_BASE3` pick the sprite base in **8 KiB banks**.
`VT_VID1_SPR_W16` and `VT_VID1_SPR_H16` form one 2-bit size field (`8×8`, `16×8`, `8×16`, `16×16`).

Large packed sprites store continuous row-major pixels—never 8×8 subtiles:

```text
Sprite size   4bpp bytes   4bpp row layout          8bpp bytes   8bpp row layout
 8 x 8          32 B        8 rows x  4 B (2 px/B)    64 B        8 rows x  8 B (1 px/B)
16 x 8          64 B        8 rows x  8 B            128 B        8 rows x 16 B
 8 x 16         64 B       16 rows x  4 B            128 B       16 rows x  8 B
16 x 16        128 B       16 rows x  8 B            256 B       16 rows x 16 B (R21)
```

- **NTRAM 4bpp sprites (`A6Plus` [R16]):** Set `VT_SPR_TILE_SRC = $01` and `VT_EXT_VID2 = VT_VID2_EXT | VT_VID2_BIT1`.
  Fetches up to 48 `8×8` 4bpp tiles from NTRAM (`$3400–$39FF`); keep BG off under horizontal mirroring.

## OAM tables (64-sprite vs. 128-sprite planar)

Standard mode uses interleaved 256-byte NES OAM (`64 × [Y, tile, attr, X]`; [NESdev OAM]).
Setting `VT_VID1_SPR_128` and `VT_VID2_NEW_SPR` switches to **128 sprites** in four 128-byte planar arrays (`512 B`):

```text
512-byte planar shadow OAM (128 sprites, index i = 0..127):
  +$000 + i : Y coordinate (bits 7..0; $F8 hides sprite)
  +$080 + i : Tile index bits 7..0
  +$100 + i : Attr byte:
                [7:6] V/H flip (VT_VID1_SPR_NEG=0) OR Y8/X8 sign bits (VT_VID1_SPR_NEG=1)
                [5]   behind-BG priority (SPR_NEG=0) OR 4bpp subpalette b2 (SPR_NEG=1, R14)
                [4:2] VT_SPR_TILE_HI (tile bits 10..8 -> 2048 tiles; masked off if VT_VID0_SPR_1K=1)
                [1:0] 4bpp subpalette bits 1..0
  +$180 + i : X coordinate (bits 7..0)
```

## Uploading 512-byte planar OAM

Write `VT_EXT_VID1` and `VT_EXT_VID2` before uploading so `VT_SPR_HIGH` is active:

```asm
; Upload 512-byte planar OAM from OAM_BUF ($0200-$03FF)
    lda #$00
    sta VT_SPR_HIGH          ; page 0 (bytes 0..255)
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
    lda #$01
    sta VT_SPR_HIGH          ; page 1 (bytes 256..511)
    lda #$00
    sta OAMADDR
    lda #(>OAM_BUF + 1)
    sta OAMDMA
    lda #$00
    sta VT_SPR_HIGH
```

## Caveats

- Extended sprite formats come from [reference dumps](references.md#reference-dumps) ([R16], [R19]–[R21]), MAME ([R1]) and NintendulatorNRS ([R14]).
  The A6Plus showed 80 sprites at once, and solid-colour `8×8` NTRAM sprites ([R35]).
- **ROM sprites fail in 128-sprite mode on the A6Plus ([R35]):** Store 4bpp tiles in NTRAM instead.
  The stock loader does so, in 64-sprite mode with BG off ([R16]).
- The likely cause is slow flash (strong inference), which delivers one 16-bit word per two fetches.
  A `16×16` 4bpp line shows words `old, 0, 0, 2`, where `old` is left over from the previous sprite.
- An SPI board with ROM sprites ([R20]) first sets `VT_XIP_BUS_CPU2X`, but that hangs the A6Plus ([R35]).
  `VT_XIP_BUS_BIT1`, `VT_CPU_5MHZ` and `VT_CPU_EXT2421` make no difference.
- 8bpp sprites need `VT_PPU_MODE1` `$86` or `$9E`, and always appear as `8×8` ([R35]).
  `rtvgc300`, a VT389 board ([R21]), sets `16×16`, and [R14] allows up to `8×16`.
- Standard 64-sprite OAM DMA leaves sprites 64–127 unchanged on the A6Plus ([R35]).
  Hide all 128 before leaving planar mode, or the old ones reappear on return.
- `VT_SPR_DMA_HI` copies 512 bytes of OAM in [R1] and [R14].
  On the A6Plus it copied nothing at either CPU speed ([R35]), so use `VT_SPR_HIGH`.

[NESdev OAM]: https://www.nesdev.org/wiki/PPU_OAM "NESdev Wiki: PPU OAM"
[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R35]: ../hwref/sources.toml "A6Plus console run: tests 1-6"
