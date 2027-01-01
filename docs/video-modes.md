# Observed video modes

Known `VT_PPU_MODE1` and `VT_EXT_VID0–2` combinations from [dumps](dumps.md), as starting points for tests.
See [video](video.md) for what each mode means and [vt_video.toml](../hwref/regs/vt_video.toml) for the bits.
Decode any value with `hwref.py decode` ([tools](../tools/README.md#hardware-registers)).

**Table 1.** Video modes in reference dumps

| Dump | `VT_EXT_VID0` | `VT_EXT_VID1` | `VT_EXT_VID2` | `VT_PPU_MODE1` | Mode |
| --- | --- | --- | --- | --- | --- |
| R16 | `$88` | `$00` | `$00` or `$10` | `$00` | 2bpp NES mode |
| R16 | `$10` | `$00` | `$0A` | `$80` | 4bpp sprites from NTRAM |
| R16 | `$32` | `$09` | `$0B` | `$80` | 8bpp, NES-style OAM (unused code) |
| R19 | `$2A` | `$00` | `$1B` | `$9E` | 8bpp, 8-bit background tiles |
| R19 | `$22` | `$00` | `$1B` | `$9E` | 8bpp, 10-bit background tiles |
| R19 | `$AA` | `$00` | `$18` | `$9E` | 8bpp, tile bases from `VT_CHR_BANK2`/`0` |
| R19 | `$E6` | `$00` | `$1B` | `$9E` | 8bpp, high-resolution bit set |
| R19 | `$22` | `$09` | `$0F` | `$9E` | 8bpp, 128 planar sprites |
| R20 | `$12` | `$09` | `$0F` | `$80` | 8bpp background, 4bpp sprites |
| R21 | varies | `$0F` | `$0F` | `$86` | `16×16` sprites |

R20 shows that `VT_PPU_MODE1` bits 4–1 are not needed once `VT_VID2_EXT` is set.
Role of `VT_VID2_BIT4` (APU mute in R14) is [open](todo.md).
