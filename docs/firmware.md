# Reference flash firmware

This page describes the known reference dump for reverse engineers.
The owner has not supplied a verified readback of their physical flash.

**Table 1.** Reference fingerprint

| Field | Value |
| --- | --- |
| MAME machine | `a6plus` |
| Flash file | `w25q64jv.u3` |
| Size | 8 MiB (8,388,608 bytes) |
| CRC32 | `c62f9570` |
| SHA-1 | `eed64d7b022a1274892992ec53d41f189679ebd3` |

The supplied file matches the MAME entry (R1). The reference contains
6502 code and embedded data. It is not a distributable project asset.

The LCD routines use GPIO and VT LCDC registers. See [panel](panel.md)
for table offsets and signal inference.

## Loading

The stock menu runs from SPI NOR. The firmware reportedly loads TF card games into flash before execution (R1, R8).
The MAME driver is not proof of exact flash programming behavior.

The card format and safe substitution limits live in [sd-card](sd-card.md).
Bank and RAM annotations live in the [disassembly map](../disasm/README.md).
Inspect a private dump with the [host tool](../tools/README.md#flash-inspection).
