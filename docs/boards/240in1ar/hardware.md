# Touch-panel board (`240in1ar`)

Hardware seen in the `240in1ar` dump ([R19]), a VT369 board with 128 MiB of parallel flash.
Shared behavior lives in [video](../../video.md), [banking](../../banking.md) and [peripherals](../../peripherals.md).

The routines behind these facts are labelled in [disasm/240in1ar](../../../disasm/240in1ar).
All claims here carry `dump` evidence; none is tested on a console.

- **Touch panel:** A four-wire resistive panel sits on Port D bits 0–3.
  ADC input `$39` reads X and `$38` reads Y.
- **Opcodes:** Most code uses the D1/D4 opcode swap, while some banks hold plain 6502 code.
  `VT_ROM_CRYPT` switches between them.

[R19]: ../../../hwref/sources.toml "240in1ar reference flash dump"
