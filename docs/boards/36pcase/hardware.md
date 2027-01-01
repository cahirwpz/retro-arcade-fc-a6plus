# SPI multicart (`36pcase`)

Hardware seen in the `36pcase` dump ([R20]), a VT369 board with 2 MiB of SPI flash.
Shared behavior lives in [video](../../video.md) and [banking](../../banking.md).

The routines behind these facts are labelled in [disasm/36pcase](../../../disasm/36pcase).
All claims here carry `dump` evidence; none is tested on a console.

Most code uses the D1/D4 opcode swap, while the menu runs plain 6502 code.
The menu is the only known user of 16-bit nametables.

[R20]: ../../../hwref/sources.toml "36pcase reference flash dump"
