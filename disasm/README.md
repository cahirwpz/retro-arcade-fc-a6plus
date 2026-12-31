# Disassembly map

This directory stores Git-tracked `da65` metadata for the reference
[flash image](../docs/firmware.md) and the SPU ROM. Generated listings stay outside Git.

## Mapped segments

**Table 1.** Tracked `da65` segment files

| Segment | File offset | Size | CPU range | Role |
| --- | --- | --- | --- | --- |
| `bank_7f` | `0x0FE000` | `0x2000` | `$E000–$FFFF` | Menu entry (`VT_BASE=$0040`), I²C, LCD |
| `bank_7e` | `0x0FC000` | `0x2000` | `$C000–$DFFF` | Menu helpers, I²C primitives, tables |
| `bank_3f` | `0x07E000` | `0x2000` | `$E000–$FFFF` | Cold-boot TF loader CRT0, RAM copier |
| `bank_3e` | `0x07C000` | `0x2000` | `$C000–$DFFF` | Loader LCD, UART, `main()`, `/GAMES` UI |
| `bank_3d` | `0x07A000` | `0x2000` | `$A000–$BFFF` | SD/MMC driver and FAT16/32 logic |
| `bank_3c` | `0x078000` | `0x2000` | `$8000–$9FFF` | Generic FAT16/32 format strings |
| `ram_0800` | `0x07723A` | `0x0771` | `$0800–$0F70` | Relocated SPI flasher, cache and stubs |
| `ram_6000` | `0x076000` | `0x123A` | `$6000–$7239` | Relocated FAT/SD library code |
| `ram_723a` | `0x074000` | `0x07AE` | `$723A–$79E7` | Relocated cc65 runtime helpers |
| `spu_rom` | `0x000000` | `0x0800` | SPU `$4000–$47FF` | [SPU ROM driver](../docs/spu-rom.md) in the on-die dump |

## Shared symbol files

**Table 2.** Hardware and RAM equate files (`ASMINC` and `ca65`)

| File | Scope | Included by |
| --- | --- | --- |
| `src/inc/regs/*.inc` | NES and VT02+/VT36x register addresses | All segments (`spu_rom` uses only `spu.inc`) |
| [menu_ram.inc](menu_ram.inc) | Menu zero page and RAM windows | `bank_7e`, `bank_7f` |
| [loader_ram.inc](loader_ram.inc) | TF-card loader zero page and RAM | `bank_3c`–`3f`, `ram_*` |
| [cc65_crt.inc](cc65_crt.inc) | cc65 runtime entry points in `ram_723a` | `bank_3c`–`3f`, `ram_*` |
| [spu_ram.inc](spu_ram.inc) | SPU zero page, mailbox and voice state | `spu_rom` |

Runtime names come from exact code matches against [cc65 2.10](../docs/firmware.md#loader-toolchain).
Internal `_printf` helpers in `bank_3f` use a `pf_` prefix.

Every equate line in `*.inc` requires an inline `;` comment.
Pinned `da65` crashes if an `ASMINC` equate omits a comment.

## Usage

Render listings with the [disassembly CLI](../tools/README.md#disassembly)
or run `da65` directly from the repository root:

```sh
a6plus disasm private/flash.u3 --all --output-dir build/disasm
da65 -i disasm/bank_7f.info private/flash.u3 > build/bank_7f.s
```

Follow the [firmware-re workflow](../.agents/skills/firmware-re/SKILL.md)
when adding labels or new segments. Never commit listings, raw bytes
or commercial game names.

## On-die ROM

`spu_rom` needs the 4 KiB on-die ROM dump instead of the flash image.
`--all` picks the maps that belong to the given image:

```sh
a6plus disasm private/vt369_mask.bin --all --output-dir build/disasm
```

`da65` lacks the [SPU opcodes](../docs/spu.md#memory-regions-and-isolation).
Maps with `CPU "vt3xx_spu"` therefore need `a6plus disasm`.
It prints them as `spu_*` macros from [spu_hw.inc](../src/inc/spu_hw.inc).

The other half is the main-CPU [boot ROM](../docs/boot.md#stage-0-on-die-boot-rom).
It has no map; disassemble it as a range:

```sh
a6plus disasm private/vt369_mask.bin \
  --offset 0x800 --size 0x800 --start-addr 0x1800 --allow-unknown
```
