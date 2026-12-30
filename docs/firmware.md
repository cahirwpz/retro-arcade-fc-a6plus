# Reference flash firmware

This page identifies the reference SPI NOR dump and its physical layout.
The owner has not supplied a verified readback of their physical flash.

## Reference identity

**Table 1.** Reference fingerprint (R1)

| Field | Value |
| --- | --- |
| MAME machine | `a6plus` |
| Flash file | `w25q64jv.u3` |
| Size | 8 MiB (8,388,608 bytes) |
| CRC32 | `c62f9570` |
| SHA-1 | `eed64d7b022a1274892992ec53d41f189679ebd3` |

The supplied file matches the MAME entry (R1).
It holds 6502 code and proprietary data, so it stays outside Git.

## Physical flash map

Offsets below are raw SPI NOR byte addresses in `w25q64jv.u3` (observed).

**Table 2.** Physical regions in the 8 MiB reference dump

| Range | Size | Role |
| --- | --- | --- |
| `0x000000–0x05FFFF` | 384 KiB | All `0x00` padding |
| `0x060000–0x06FFFF` | 64 KiB | Small asset span (`0x060012–0x061ABE`), rest zero |
| `0x070000–0x07FFFF` | 64 KiB | Cold-boot TF loader, SD/FAT driver and SPI flasher |
| `0x080000–0x0FFFFF` | 512 KiB | Stock menu, LCD/I²C routines, A+B bank (`0x0E0000`) |
| `0x100000–0x1FFFFF` | 1 MiB | SD game staging area (16 × 64 KiB blocks) |
| `0x200000–0x68FFFF` | ~4.6 MiB | Built-in game PRG banks (185 entries) and CHR |
| `0x690000–0x7FFFFF` | ~1.4 MiB | Built-in game CHR graphics banks |

## Related owners

- Cold boot, `"GAMETABL"` staging and `SDSYSTEM.BIN` live in [boot](boot.md) (R8).
- LCD tables and GPIO signals live in [panel](panel.md).
- Debug UART and external SPI recovery live in [debug](debug.md).
- Card layout and header rules live in [sd-card](sd-card.md).
- Bank and RAM annotations live in the [disassembly map](../disasm/README.md).
- Inspect a private dump with the [host tool](../tools/README.md#flash-inspection).
