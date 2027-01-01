# Available video modes

All VT369 video modes available to homebrew programmers, with symbolic `hwref` register recipes.
For exact tile, nametable, RGB555 palette and OAM binary formats, see [video](video.md).
Register bitfields live in [vt_video.toml](../hwref/regs/vt_video.toml).

## Mode catalog

Every mode combines four control registers (`VT_PPU_MODE1`, `VT_EXT_VID0`, `VT_EXT_VID1`, `VT_EXT_VID2`):

**Table 1.** VT369 video modes and capabilities

| Mode | BG tiles | Sprites | Palette | Evidence |
| --- | --- | --- | --- | --- |
| 2bpp NES | 2bpp planar (CHR) | 64 × 2bpp planar | 2C02 NES | `observed` |
| 2bpp + RGB555 split | 2bpp planar (CHR) | 64 × 2bpp planar | 128 split RGB555 | `dump` ([R16]) |
| 4bpp NTRAM sprites | Off (aliases NT0) | 64 × 4bpp in NTRAM | 512 linear RGB555 | `dump` ([R16]) |
| Packed 4bpp ROM | 4bpp chunky (ROM) | 64 or 128 × 4bpp | 512 linear RGB555 | `dump` ([R19], [R20]) |
| Packed 8bpp + 4bpp spr | 8bpp chunky (ROM) | 128 × 4bpp planar | 512 linear RGB555 | `dump` ([R20]) |
| Packed 8bpp full | 8bpp chunky (ROM) | 64 or 128 × 8bpp | 512 linear RGB555 | `dump` ([R19], [R21]) |
| Legacy VT03 4bpp | 4bpp planar | 64 × 4bpp, 16 px | 128 split | `unconfirmed` ([R3]) |

BG nametables select 8-bit (`VT_VID0_BG_1K`), 10-bit (`VT_VID0_BG_1K = 0`) or 16-bit (`VT_NT_FORMAT` bit 0) indices independently.
Sprite sizes (`8×8`, `16×8`, `8×16`, `16×16`) select via `VT_VID1_SPR_W16` and `VT_VID1_SPR_H16`.
Tile bases come from `VT_TILE_BASE0–3` when `VT_VID2_TILEBASE` is set, else `VT_CHR_BANK0`/`VT_CHR_BANK2`.

## Symbolic register recipes

```asm
; --- 1. 2bpp NES + 128-entry split RGB555 palette (R16) ---
    lda #VT_PPU_COLCOMP                 ; $80
    sta VT_PPU_MODE1
    lda #VT_VID0_NES                    ; $88
    sta VT_EXT_VID0
    lda #$00
    sta VT_EXT_VID1
    sta VT_EXT_VID2

; --- 2. 4bpp sprites from NTRAM $3400-$39FF, BG off (R16) ---
    lda #VT_PPU_COLCOMP                 ; $80
    sta VT_PPU_MODE1
    lda #VT_VID0_SPR_4BPP               ; $10
    sta VT_EXT_VID0
    lda #$00
    sta VT_EXT_VID1
    lda #(VT_VID2_EXT | VT_VID2_BIT1)   ; $0A
    sta VT_EXT_VID2
    lda #$01
    sta VT_SPR_TILE_SRC                 ; fetch sprites from NTRAM

; --- 3. 8bpp BG (10-bit tiles) + 128 planar 8bpp sprites (R19) ---
;     (For 4bpp sprites: swap VT_VID0_SPR_8BPP -> VT_VID0_SPR_4BPP, R20)
;     (For 8-bit BG tiles: OR VT_VID0_BG_1K into VT_EXT_VID0)
;     (For 16x16 sprites: OR VT_VID1_SPR_W16 | VT_VID1_SPR_H16 into VT_EXT_VID1, R21)
    lda #VT_PPU_COLCOMP                 ; $80 (R19 writes $9E; bits 4-1 unneeded)
    sta VT_PPU_MODE1
    lda #(VT_VID0_BG_8BPP | VT_VID0_SPR_8BPP) ; $22
    sta VT_EXT_VID0
    lda #(VT_VID1_SPR_128 | VT_VID1_SPR_NEG)  ; $09
    sta VT_EXT_VID1
    lda #(VT_VID2_EXT | VT_VID2_NEW_SPR | VT_VID2_BIT1 | VT_VID2_TILEBASE) ; $0F
    sta VT_EXT_VID2                     ; set before loading CGRAM or OAM

; --- 4. Return to plain 2bpp NES mode ---
    lda #$00
    sta PPUMASK                         ; blank PPU first
    sta VT_PPU_MODE1
    sta VT_EXT_VID1
    sta VT_EXT_VID2
    sta VT_SPR_TILE_SRC
    lda #VT_VID0_NES                    ; $88
    sta VT_EXT_VID0                     ; then restore VT_CHR_OUTER/VT_CHR_MASK
```

## Uploading planar OAM

Write `VT_EXT_VID1` and `VT_EXT_VID2` first, clear `VT_SPR_HIGH` and `OAMADDR`, then run two `OAMDMA` writes.
MAME ([R1]) and NintendulatorNRS ([R14]) also trigger a 512-byte copy on a `VT_SPR_DMA_HI` write ([open](todo.md)).

## Caveats

- `36pcase` ([R20]) confirms `VT_PPU_MODE1` bits 4–1 are unnecessary once `VT_VID2_EXT` is set.
- `VT_VID2_BIT1` is set in most dump recipes, while `VT_VID2_BIT4` (APU mute in [R14]) remains [open](todo.md).
  `VT_VID0_HIRES` and `16×16` 8bpp sprites (`rtvgc300`, [R21]) are also unverified on silicon.
- Leaving extended mode requires restoring `VT_CHR_OUTER` and `VT_CHR_MASK` ([banking](banking.md)).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
