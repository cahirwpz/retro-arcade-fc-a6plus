# Disassembly maps

This directory stores Git-tracked `da65` metadata for VT369 on-die ROMs
and supported board flash dumps. Generated listings stay outside Git.

## Shared VT369 on-die ROM (`disasm/vt369/`)

The first 2 KiB ([SPU ROM](../docs/spu-rom.md)) is identical across all observed VT369 mask ROMs.
The second 2 KiB (`VT_BOOT_ROM`) varies across three observed revisions.

**Table 1.** Shared VT369 on-die map and symbols

| File | Range | Role |
| --- | --- | --- |
| `vt369/spu_rom.info` | `0x000–0x7FF` → `SPU_ROM` | Stock ADPCM and synth driver (`CPU "vt3xx_spu"`) |
| [vt369/spu_ram.inc](vt369/spu_ram.inc) | SPU ZP & shared RAM | Mailbox and voice state symbols |

## A6Plus flash maps (`disasm/a6plus/`)

Maps for the 8 MiB [A6Plus flash](../docs/boards/a6plus/firmware.md),
using [a6plus/menu_ram.inc](a6plus/menu_ram.inc), [a6plus/loader_ram.inc](a6plus/loader_ram.inc)
and [a6plus/cc65_crt.inc](a6plus/cc65_crt.inc).

**Table 2.** A6Plus mapped flash segments

| Segment | File offset | Size | CPU range | Role |
| --- | --- | --- | --- | --- |
| `bank_7f` | `0x0FE000` | `0x2000` | `$E000–$FFFF` | Menu entry (`VT_BASE=$0040`), I²C, LCD |
| `bank_7e` | `0x0FC000` | `0x2000` | `$C000–$DFFF` | Menu helpers, I²C primitives, tables |
| `bank_7c` | `0x0F8000` | `0x2000` | `$8000–$9FFF` | Built-in game descriptors |
| `bank_3f` | `0x07E000` | `0x2000` | `$E000–$FFFF` | Cold-boot TF loader CRT0, RAM copier |
| `bank_3e` | `0x07C000` | `0x2000` | `$C000–$DFFF` | Loader LCD, UART, `main()`, `/GAMES` UI |
| `bank_3d` | `0x07A000` | `0x2000` | `$A000–$BFFF` | SD/MMC driver and FAT16/32 logic |
| `bank_3c` | `0x078000` | `0x2000` | `$8000–$9FFF` | Generic FAT16/32 format strings |
| `ram_0800` | `0x07723A` | `0x0771` | `$0800–$0F70` | Relocated SPI flasher, cache and stubs |
| `ram_6000` | `0x076000` | `0x123A` | `$6000–$7239` | Relocated FAT/SD library code |
| `ram_723a` | `0x074000` | `0x07AE` | `$723A–$79E7` | Relocated cc65 runtime helpers |

## GB-50 flash maps (`disasm/gb50_150/`)

Starter maps for the 16 MiB [GB-50 flash](../docs/boards/gb50_150/hardware.md),
using [gb50_150/loader_ram.inc](gb50_150/loader_ram.inc).

**Table 3.** GB-50 mapped flash segments

| Segment | File offset | Size | CPU range | Role |
| --- | --- | --- | --- | --- |
| `bank_3f` | `0x07E000` | `0x2000` | `$E000–$FFFF` | Cold-boot reset (`$F859`) and vectors |
| `bank_46` | `0x08C000` | `0x2000` | `$C000–$DFFF` | UART `$057B` init (`$CD5B`) and TX helper |
| `bank_47` | `0x08E000` | `0x2000` | `$E000–$FFFF` | SD-card loader CRT0 (`$F1C6`) and vectors |

## Maps of other boards

These maps cover only routines that show [hardware behavior](../docs/dumps.md#what-to-record).
Everything else in those images stays unmapped.

**Table 4.** Hardware routines mapped on other boards

| Board | Segments | Shows |
| --- | --- | --- |
| `240in1ar` | `bank_3e`, `bank_3f` | Raster splits, video modes and DMA |
| `240in1ar` | `bank_3fe`, `bank_43f`, `bank_3a3e` | `$6000` ROM, serial port and touch ADC |
| `36pcase` | `bank_3e` | 16-bit nametables, sprites and `$6000` ROM |
| `rtvgc300` | `bank_3e`, `bank_826`, `bank_827` | [VT389](../docs/boards/rtvgc300/hardware.md) DMA, ADC, SPU start, UART receive and keys |

Use `CPU "6502_plain"` for plain code on a board with an opcode swap.

## Usage

Render listings via [vt369 disasm](../tools/README.md#disassembly) (`--board` auto-detects known dumps):

```sh
vt369 disasm roms/a6plus/w25q64jv.u3 --all --output-dir build/disasm/a6plus
vt369 disasm roms/gb50_150/w25q128jvsiq.bin --all --output-dir build/disasm/gb50_150
vt369 disasm roms/a6plus/vt369_mask.bin --all --output-dir build/disasm/vt369
```

Every `*.inc` equate line requires an inline `;` comment for pinned `da65`.
Follow the [firmware-re workflow](../.agents/skills/firmware-re/SKILL.md) when extending maps.
