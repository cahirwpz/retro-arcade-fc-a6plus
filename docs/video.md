# Extended video modes

VT369 register bits for packed tiles, RGB555 palettes and 128 sprites.
Roles come from the reference dump, MAME and NintendulatorNRS (R1, R14).
None are confirmed on the live console yet; the [tester](../src/README.md) probes them.

## Mode registers

**Table 1.** Extended video control bits

| Register | Bits | Role | Evidence |
| --- | --- | --- | --- |
| `$201C` | 1–0 | BG depth: `01` 4bpp, `10` 8bpp | R14; `$32` in dump |
| `$201C` | 2 | High-resolution mode | R1, R14 |
| `$201C` | 3, 7 | 1 KiB tile base units for BG, sprites | R14; `$88` in dump |
| `$201C` | 5–4 | Sprite depth: `01` 4bpp, `10` 8bpp | R1, R14; `$10` in dump |
| `$201D` | 0 | 128 sprites and `$2008` OAM page select | R14; `$09` in dump |
| `$201D` | 1, 2 | Sprites 16 pixels wide (4bpp), 16 lines tall | R14 |
| `$201E` | 0 | Tile bases from `$2020–$2023` | R14; `$0B` in dump |
| `$201E` | 2 | Planar 512-byte sprite table | R1, R14 |
| `$201E` | 3 | Packed tiles and linear RGB555 palette | R14; `$0A`, `$0B` in dump |
| `$201E` | 4 | Mutes the APU in R14; role [open](todo.md) | `$10` in dump |
| `$2050` | 0 | 16-bit nametable entries | R14 |
| `$2051` | 0 | Sprite tiles from NTRAM | Inferred from dump |

Tile bases count 8 KiB banks from `VT_BASE`.
Bit equates live in [vt_ppu.inc](../src/inc/vt_ppu.inc).

## Stock settings

**Table 2.** Video modes in the reference dump

| Code | `$201C` | `$201D` | `$201E` | `$2010` |
| --- | --- | --- | --- | --- |
| Launched SD games (`ram_0800:$0D53`) | `$88` | `$00` | `$10` | `$00` |
| Launched built-in games (`bank_7f:$E950`) | `$88` | `$00` | `$00` | `$00` |
| Loader progress screen (`bank_3e:$C334`) | `$10` | `$00` | `$0A` | `$80` |
| 8bpp menu page (`bank_7f:$E85E`) | `$32` | `$09` | `$0B` | `$80` |

No mapped code reaches the 8bpp menu page.
The progress screen draws sprites only (`PPUMASK=$10`).
Its 32-byte 4bpp tiles sit in NTRAM at `$3400–$39FF` with `$2051=$01`.

## Palettes

With `$201E` bit 3 set, `$5000–$53FF` holds 512 little-endian RGB555 words.
Entries 0–255 colour the background and 256–511 the sprites.
Red uses bits 14–10, green 9–5 and blue 4–0.

With bit 3 clear, `$2010=$80` selects a split 128-entry palette.
Low bytes sit at PPU `$3F00–$3F7F` and high bytes at `$3F80–$3FFF`.
R14 reads those as RGB555; MAME uses VT03 12-bit colour.

The loader's `palette_dma` (`bank_3f:$FDCF`) sends this layout from `$0300`.

Set `$201E` before loading `$5000–$53FF`.
Otherwise `$5200` aliases `$5000` in R14.

## Leaving an extended mode

Restore `$2018` and `$201A`, which place CHR after PRG.
The launcher sets `$2018=$00` and `$201A=$24` for 32 KiB PRG and 32 KiB CHR.
Set `$201D` and `$201E` before uploading 512-byte sprite data.
