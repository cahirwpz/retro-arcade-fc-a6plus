# Host tools

The CLI uses Python 3 and the standard library only.
Input and output files stay outside Git.

Scripts that only judge the repository belong in `checks/`.
Shared modules sit in `vt369lib/` and never import a command.

After `source ./activate`, run it as `vt369` from any directory.
Without the virtual environment, invoke `python3 tools/vt369.py` from
the repository root.

## Disassembly

```sh
python3 tools/vt369.py disasm --board a6plus --list
python3 tools/vt369.py disasm --board gb50_150 --list
python3 tools/vt369.py disasm roms/a6plus/w25q64jv.u3 --all --output-dir build/disasm
python3 tools/vt369.py disasm roms/gb50_150/w25q128jvsiq.bin --all --lint
python3 tools/vt369.py disasm roms/a6plus/w25q64jv.u3 \
  --offset 0x0e6000 --size 0x2000 --start-addr 0xe000
```

This runs `da65` with the tracked [disassembly maps](../disasm/README.md)
or an ad-hoc `--offset`/`--size`/`--start-addr` range.
`--board` is auto-detected from flash SHA-1s.
`opcode_swap` comes from [consoles.json](../docs/consoles.json) by parent folder or `--console`.

Pass `--swap` to override opcode unswapping, or `--cpu vt3xx_spu` for embedded SPU code.
The shared SPU ROM map needs any 4 KiB VT369 on-die ROM dump.
Pass `--lint` to catch misaligned labels and inline `.byte` runs; add `--strict`
to fail on warnings.

## Card image builder

```sh
make card
python3 tools/consoles.py validate
python3 tools/consoles.py scan roms/ --update
python3 tools/consoles.py summary --soc vt369
python3 tools/consoles.py regs roms/ --module vt_video
python3 tools/consoles.py regs roms/ --module vt_dma --reg OAMDMA --view sequence
```

`mkcard.py` builds MBR + FAT16 card images with content-hashed `/GAMES/*.NES` names.
`consoles.py` validates [consoles.json](../docs/consoles.json), fingerprints dumps and surveys decoded register writes (`regs`).

`regs --view` decodes straight-line code instead:

- `masks`: read-modify-write masks and polled bits.
- `tuples`: values set together.
- `sequence`: write order.
- `unlisted`: addresses missing from `hwref/regs/`.

Views scan plain and swapped opcodes, because some boards run both.

## Hardware registers

```sh
make hwref
python3 tools/hwref.py check
python3 tools/hwref.py decode VT_EXT_VID1 '$0F'
```

`hwref.py` validates `hwref/`, regenerates `src/inc/` headers and decodes register bytes (`decode`).
From `hwref/memory.toml` it also builds the memory headers and the tables in [memory-map](../docs/memory-map.md) (`vt369lib/memmap.py`).

`hwref/spu_isa.toml` gives the SPU macros and the disassembler's opcodes.
`hwref/sources.toml` gives the list of [sources](../docs/references.md#sources).

## Tests

```sh
python3 -m unittest discover -s tools -p '*_tests.py'
```

All test fixtures are synthetic. No hardware or stock dumps are required.
