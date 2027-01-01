# Observed video modes

Known `VT_PPU_MODE1` and `VT_EXT_VID0–2` combinations from [reference dumps](references.md#reference-dumps), useful as test starting points.
See [video](video.md) for mode mechanics and [vt_video.toml](../hwref/regs/vt_video.toml) for bitfields.
Decode any register value with `hwref.py decode` ([tools](../tools/README.md#hardware-reference)).

**Table 1.** Video modes observed in reference dumps (`dump` evidence)

| Source | `VT_EXT_VID0` | `VT_EXT_VID1` | `VT_EXT_VID2` | `VT_PPU_MODE1` | Mode |
| --- | --- | --- | --- | --- | --- |
| A6Plus ([R16]) | `$88` | `$00` | `$00` or `$10` | `$00` | 2bpp NES mode (built-in / SD launch) |
| A6Plus ([R16]) | `$10` | `$00` | `$0A` | `$80` | 4bpp sprites from NTRAM (`$3400–$39FF`) |
| A6Plus ([R16]) | `$32` | `$09` | `$0B` | `$80` | 8bpp, NES-style OAM (unused menu code) |
| 240in1ar ([R19]) | `$2A` | `$00` | `$1B` | `$9E` | 8bpp, 8-bit background tiles |
| 240in1ar ([R19]) | `$22` | `$00` | `$1B` | `$9E` | 8bpp, 10-bit background tiles |
| 240in1ar ([R19]) | `$AA` | `$00` | `$18` | `$9E` | 8bpp, tile bases from `VT_CHR_BANK2`/`0` |
| 240in1ar ([R19]) | `$E6` | `$00` | `$1B` | `$9E` | 8bpp, high-resolution bit set |
| 240in1ar ([R19]) | `$22` | `$09` | `$0F` | `$9E` | 8bpp, 128 planar sprites |
| 36pcase ([R20]) | `$12` | `$09` | `$0F` | `$80` | 8bpp background, 4bpp sprites |
| rtvgc300 ([R21]) | varies | `$0F` | `$0F` | `$86` | `16×16` sprites |

## Caveats

- `36pcase` ([R20]) shows `VT_PPU_MODE1` bits 4–1 are unnecessary once `VT_VID2_EXT` is set.
- `VT_VID2_BIT4` (APU mute in NintendulatorNRS, [R14]) remains [open](todo.md) on live silicon.

[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
