# Touch-panel board (`240in1ar`) hardware

Board overview for `240in1ar` (dump [R19]), a parallel-flash VT369 board.
Shared VT369 behavior lives in [video](../../video.md), [banking](../../banking.md) and [peripherals](../../peripherals.md).
All findings below come from flash disassembly (`dump` evidence); none is tested on a console.

**Table 1.** Identified `240in1ar` hardware (`dump`, [R19])

| Item | Finding | Evidence |
| --- | --- | --- |
| SoC | VT369 (D1/D4 opcode swap; plain 6502 banks via `VT_ROM_CRYPT`) | `dump` |
| Storage | 128 MiB parallel flash; no TF/SD slot observed | `dump` |
| Touch panel | Four-wire resistive panel on Port D bits 0–3 (ADC `$39` X, `$38` Y) | `dump` |
| Disassembly | Labelled routines in [disasm/240in1ar](../../../disasm/240in1ar) | `dump` |

## Board notes

- Most code uses the D1/D4 opcode swap, while some banks execute plain 6502 code.
- `VT_ROM_CRYPT` switches between swapped and unswapped opcode fetch.

[R19]: ../../../hwref/sources.toml "240in1ar reference flash dump"
