# Host tools

Four Python scripts without dependencies, except `da65` and `mtools`.
Run each with `--help` for its options.

Private dumps and output stay outside Git.
Shared modules sit in `vt369lib/`; scripts that judge the repository sit in `checks/`.

## Hardware reference

```sh
make hwref
python3 tools/hwref.py decode VT_EXT_VID1 '$0F'
```

`make hwref` generates the headers in `src/inc/` from `hwref/`; `make check` tells when they are stale.
It refuses clashing addresses, overlapping bits and [evidence](../docs/references.md#evidence) without proof.
`decode` names the bits of a register value.

## Disassembly

```sh
python3 tools/disasm.py roms/a6plus/w25q64jv.u3 --all
python3 tools/disasm.py roms/a6plus/w25q64jv.u3 --segment bank_3f
python3 tools/disasm.py roms/a6plus/w25q64jv.u3 \
  --offset 0x0e6000 --size 0x2000 --start-addr 0xe000
```

This runs `da65` with the [maps](../disasm/README.md) of the board, or on a range without a map.
It undoes opcode swaps and decodes SPU instructions, which `da65` cannot do.
A map with a label inside an instruction is an error.

## Surveying a dump

```sh
python3 tools/survey.py DUMP --swap d1_d4
python3 tools/survey.py DUMP --view values --module vt_video
python3 tools/survey.py DUMP --view unlisted
```

Start with the first command: it shows which register modules the code uses.

MAME names the opcode swap of many boards.
Otherwise try each `--swap` until `disasm.py` shows sensible code at the reset vector.
The other views show values, bit masks, write order and registers missing from `hwref/`.

To cite a dump, add it to [sources.toml](../hwref/sources.toml) and its board to [consoles.toml](../hwref/consoles.toml).

## Card image builder

`make card` packs both ROMs into `build/card.img` with [mkcard.py](mkcard.py).
Names under `/GAMES` contain a hash, so the stock loader never runs a stale cached ROM.
