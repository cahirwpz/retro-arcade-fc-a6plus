# Reference flash firmware

Hardware-hacking reference for the A6Plus SPI NOR dump and its physical flash layout.
Homebrew authors only touch the 1 MiB staging window (`0x100000–0x1FFFFF`, see [boot](boot.md#staging-and-gametabl-cache)).
Live hardware readback confirmed how the owner's specimen compares below.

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

## Loader toolchain

The TF loader (`bank_3c`–`3f`, `ram_*`) is C code linked with the cc65 2.10 runtime.
This is a strong inference from exact code matches (R1, R15).

- `condes.s` matches only revisions from 2003-12-14 to 2004-03-24.
- The shift helpers predate the rewrite of 2004-07-05.
- cc65 changed its version from 2.9 to 2.10 on 2003-12-26.

A later 2.10.x release could carry the same files.
The dump records no `ca65` version; `ca65` ships with cc65, so 2.10 is likely.
The stock menu (`bank_7e`–`7f`) shows no cc65 runtime.

## Owner flash comparison

Readback via [dumper.nes](../../../src/README.md) verified an 8 MiB dump of the
owner's flash (observed on hardware).
The dump stays outside Git.

- `0x000000–0x07FFFF` (full 512 KiB boot, SD/FAT loader and `bank_3e` LCD
  driver) matches `w25q64jv.u3` byte-for-byte.
- `110/128` 8 KiB banks in the first 1 MiB match identically.
- Menu code (`bank_7f`, `RESET=$EBC4` vs `$E611`) and built-in games
  (`0x200000–0x7FFFFF`) are a different factory revision.
- Both ST7789 LCD tables (`0x07c263` and `0x0feb6a`) match the reference
  tables byte-for-byte.
- The owner's `bank_7f` keeps the bit-banged I²C `$E0/$E1` loader
  (`$E540–$E6EF`) and executes `JSR $0126`/`$012E`/`$0132` from reg `$C1`.

## Related owners

- Cold boot, `"GAMETABL"` staging and `SDSYSTEM.BIN` live in [boot](boot.md) (R8).
- LCD tables and GPIO signals live in [panel](panel.md).
- Debug UART lives in [uart](../../uart.md); external SPI recovery lives in [recovery](../../recovery.md).
- Card layout and header rules live in [sd-card](sd-card.md).
- Bank and RAM annotations live in the [disassembly map](../../../disasm/README.md).
- Inspect a private dump with the [host tool](../../../tools/README.md#flash-inspection).
