# Disassembly maps

This directory stores Git-tracked `da65` metadata for VT369 on-die ROMs
and supported board flash dumps. Generated listings stay outside Git.

Each `.info` file defines one segment: its file offset, size and CPU address.
The header comment says what it contains. Print the segments of a board with:

```sh
python3 tools/disasm.py --board a6plus --list
```

## Shared VT369 on-die ROM (`disasm/vt369/`)

The first 2 KiB ([SPU ROM](../docs/spu-rom.md)) is identical across all observed VT369 mask ROMs.
The second 2 KiB (`VT_BOOT_ROM`) varies across three observed revisions.

[spu_rom.info](vt369/spu_rom.info) maps the first part, and
[spu_ram.inc](vt369/spu_ram.inc) names its mailbox and voice state.

## Board maps

- **[a6plus](a6plus):** SD loader and stock menu of the [A6Plus flash](../docs/boards/a6plus/firmware.md).
- **[gb50_150](gb50_150):** Starter maps of the [GB-50 flash](../docs/boards/gb50_150/firmware.md).
- **[240in1ar](240in1ar), [36pcase](36pcase), [rtvgc300](rtvgc300):** Only routines that show [hardware behavior](../docs/references.md#reference-dumps).

RAM and runtime symbols are in the `*.inc` files next to the maps.
Use `CPU "6502_plain"` for plain code on a board with an opcode swap.

## Usage

[disasm.py](../tools/README.md#disassembly) recognizes our dumps and writes to `build/disasm/`:

```sh
python3 tools/disasm.py roms/a6plus/w25q64jv.u3 --all
python3 tools/disasm.py roms/a6plus/vt369_mask.bin --all
```

Every `*.inc` equate line requires an inline `;` comment for pinned `da65`.
Follow the [firmware-re workflow](../.agents/skills/firmware-re/SKILL.md) when extending maps.
