# GB-50 reference flash firmware

Hardware-hacking reference for the GB-50 16 MiB SPI NOR dump ([R18], `dump` evidence).
For board components and SoC links, see [hardware](hardware.md).

## Physical flash map

Offsets below are raw SPI NOR byte addresses in the 16 MiB factory image (`dump`, [R18]).

**Table 1.** Physical regions in the 16 MiB GB-50 reference dump

| Range | Size | Role |
| --- | --- | --- |
| `0x000000–0x0FFFFF` | 1 MiB | Cold-boot bank (`bank_3f`) and SD loader (`bank_44–47`) |
| `0x100000–0x7AFFFF` | 6848 KiB | Built-in menu assets and bundled ROM space |
| `0x7B0000–0x7DFFFF` | 192 KiB | Blank `0xFF` gap |
| `0x7E0000–0x80FFFF` | 192 KiB | Trailing metadata / reserved blocks |
| `0x810000–0xFFFFFF` | 8128 KiB | Blank `0xFF` SD-card staging window (`0x800000` base, MAME [R1]) |

## Loader notes

The GB-50 firmware shares the same VRT `cc65` SD-loader lineage as [A6Plus](../a6plus/firmware.md):

- **UART banner:** `bank_46:uart_init` writes divider `$057B` and prints `VT369 SDCARD TEST V1.4` and `COM 115200bps,DataBits:8,Stopbits:1`.
- **Updater hazard:** The loader reads `/GAMES/SDSYSTEM.BIN`.
  Back up flash and see [recovery](../../recovery.md) before testing writes.
- **Disassembly maps:** Starter banks live in [disasm/gb50_150](../../../disasm/README.md).

[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R18]: ../../../hwref/sources.toml "GB-50 reference flash dump"
