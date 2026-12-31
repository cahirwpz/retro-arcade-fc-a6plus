# Extended video modes

How to lay out tiles, palettes and 128-sprite OAM beyond 2bpp NES PPU rendering.
Register definitions live in [vt_video.toml](../regs/vt_video.toml) (generating [vt_video.inc](../src/inc/vt_video.inc)).
Roles come from the dump, MAME (R1) and NintendulatorNRS (R14); [tester](../src/README.md) console checks remain open.

## Tile layout and addressing

Unlike NES planar 2bpp tiles, VT369 extended modes fetch linear chunky pixels from ROM.
`VT_TILE_BASE0–3` set separate BG and sprite bases in 8 KiB banks from `VT_BASE`.
`VT_VID2_TILEBASE` selects those bases; clearing it falls back to `VT_CHR_BANK0`/`VT_CHR_BANK2`.

- **Packed 4bpp (8×8):** 32 bytes per tile, 4 bytes per row, two pixels per byte.
  Low nibble is left, high nibble is right; colour 0 is transparent across 16-colour subpalettes.
- **Packed 8bpp (8×8):** 64 bytes per tile, indexing all 256 colours directly (colour 0 transparent).
- **Large sprites (`$201D` `W16`/`H16`):** `8×8`, `16×8` (4bpp), `8×16` and `16×16` (128 B in 4bpp).
  Reference dumps use `16×8` 4bpp (`240in1ar` `$0B`) and `16×16` 8bpp (`rtvgc300` `$201C=$22`, `$201D=$0F`).
- **NTRAM sprites:** `VT_SPR_TILE_SRC` fetches 32-byte 4bpp sprite tiles from NTRAM (`$3400–$39FF`).
  Keep BG off (`PPUMASK=$10`) under horizontal mirroring because `$3400` aliases nametable 0.

Nametables stay 8-bit by default; `VT_NT_FORMAT` bit 0 selects 16-bit little-endian tile numbers (R14).

## Palettes

Both RGB555 layouts store 16-bit little-endian words (R 14–10, G 9–5, B 4–0):

- **Linear 512-entry RGB555 (`VT_VID2_EXT` set):** `$5000–$51FF` holds 256 BG colours and `$5200–$53FF` holds 256 sprite colours.
  Write `VT_EXT_VID2` before loading `$5000–$53FF`, or `$5200` aliases `$5000` in R14.
- **Split 128-entry RGB555 (`VT_VID2_EXT` clear, `VT_PPU_COLCOMP` set):** Works even in 2bpp NES mode.
  PPU `$3F00–$3F7F` holds low bytes; `$3F80–$3FFF` holds high bytes (RGB555 in R14; VT03 12-bit in R1).

## 128-sprite planar OAM

`VT_VID1_SPR_128` and `VT_VID2_NEW_SPR` replace interleaved 256-byte OAM with 512 planar bytes.
Shadow OAM uses four 128-byte arrays: Y (`+$000`), tile (`+$080`), attributes (`+$100`) and X (`+$180`).

Write `VT_EXT_VID1` and `VT_EXT_VID2` before uploading.
Upload via two `$4014` DMAs toggled by `VT_SPR_HIGH`, or one 512-byte write to `VT_SPR_DMA_HI`.

## Leaving an extended mode

Blank the PPU, clear `VT_PPU_MODE1`, `VT_EXT_VID1`, `VT_EXT_VID2` and `VT_SPR_TILE_SRC`, and set `VT_EXT_VID0` to `VT_VID0_NES`.
Restore `VT_CHR_OUTER` and `VT_CHR_MASK` to place CHR after PRG ([banking](banking.md); `$00`/`$24` for 32 KiB each).
For direct NTRAM/CGRAM writes and bulk VRAM DMA, see [vram](vram.md).

## Stock firmware modes

Reference dump snapshots provide known mode combinations for firmware analysis.

**Table 1.** Video modes observed in the reference dump

| Code | `$201C` | `$201D` | `$201E` | `$2010` |
| --- | --- | --- | --- | --- |
| Launched SD games (`ram_0800:$0D53`) | `$88` | `$00` | `$10` | `$00` |
| Launched built-in games (`bank_7f:$E950`) | `$88` | `$00` | `$00` | `$00` |
| Loader progress screen (`bank_3e:$C334`) | `$10` | `$00` | `$0A` | `$80` |
| 8bpp menu page (`bank_7f:$E85E`, unreachable) | `$32` | `$09` | `$0B` | `$80` |

`bank_3e` uses NTRAM sprites (`$3400–$39FF`, `PPUMASK=$10`).
`bank_3f:palette_dma` sends the split `$2010=$80` layout from `$0300`.
Role of `$201E` bit 4 (APU mute in R14) is [open](todo.md).
