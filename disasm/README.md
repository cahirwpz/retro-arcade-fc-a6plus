# Disassembly maps

This directory stores Git-tracked `da65` metadata for VT369 on-die ROMs
and supported board flash dumps. Generated listings stay outside Git.

Each `.info` file defines one segment: its file offset, size and CPU address.
The header comment says what it contains. Print the segments of a board with:

```sh
vt369 disasm --board a6plus --list
```

## Shared VT369 on-die ROM (`disasm/vt369/`)

The first 2 KiB ([SPU ROM](../docs/spu-rom.md)) is identical across all observed VT369 mask ROMs.
The second 2 KiB (`VT_BOOT_ROM`) varies across three observed revisions.

[spu_rom.info](vt369/spu_rom.info) maps the first part, and
[spu_ram.inc](vt369/spu_ram.inc) names its mailbox and voice state.

## Board maps

- **[a6plus](a6plus):** SD loader and stock menu of the [A6Plus flash](../docs/boards/a6plus/firmware.md).
- **[gb50_150](gb50_150):** Starter maps of the [GB-50 flash](../docs/boards/gb50_150/hardware.md).
- **[240in1ar](240in1ar), [36pcase](36pcase), [rtvgc300](rtvgc300):** Only routines that show [hardware behavior](../docs/dumps.md#what-to-record).

RAM and runtime symbols are in the `*.inc` files next to the maps.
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
