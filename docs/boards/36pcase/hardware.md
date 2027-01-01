# SPI multicart (`36pcase`) hardware

Board overview for `36pcase` (dump [R20]), a 2 MiB SPI-flash VT369 multicart.
Shared VT369 behavior lives in [video](../../video.md) and [banking](../../banking.md).
All findings below come from flash disassembly (`dump` evidence); none is tested on a console.

**Table 1.** Identified `36pcase` hardware (`dump`, [R20])

| Item | Finding | Evidence |
| --- | --- | --- |
| SoC | VT369 (`vt369_std` on-die ROM [R33]; D1/D4 opcode swap) | `dump` |
| Storage | 2 MiB SPI NOR flash; no TF/SD slot observed | `dump` |
| Protection | 8-pin protection IC | `dump` |
| Disassembly | Labelled routines in [disasm/36pcase](../../../disasm/36pcase) | `dump` |

## Board notes

- Most code uses the D1/D4 opcode swap, while the menu runs plain 6502 code.
- The menu is the only studied firmware using 16-bit nametables (`VT_NT_FORMAT` bit 0).

[R20]: ../../../hwref/sources.toml "36pcase reference flash dump"
[R33]: ../../../hwref/sources.toml "36pcase on-die ROM dump"
