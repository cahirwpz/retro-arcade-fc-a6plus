# Host tools

The CLI uses Python 3 and the standard library only.
Input and output files stay outside Git.

After `source ./activate`, run it as `a6plus` from any directory.
Without the virtual environment, invoke `python3 tools/a6plus.py` from
the repository root.

## Flash inspection

```sh
python3 tools/a6plus.py flash private/flash.u3
```

This reports the size, checksums and whether the file matches the
known [reference](../docs/firmware.md).

## LCD initialization

```sh
python3 tools/a6plus.py lcd private/flash.u3
```

This decodes both tables on the known flash. Use a verified
`--offset 0x...` on an unknown dump. The decoder rejects a changed
command grammar.

See [panel](../docs/panel.md) for interpretation.

## Disassembly

```sh
python3 tools/a6plus.py disasm --list
python3 tools/a6plus.py disasm private/flash.u3 --segment bank_7f
python3 tools/a6plus.py disasm private/flash.u3 --all --output-dir build/disasm
python3 tools/a6plus.py disasm private/flash.u3 --all --lint
python3 tools/a6plus.py disasm private/flash.u3 \
  --offset 0x0e6000 --size 0x2000 --start-addr 0xe000
```

This runs `da65` with the tracked [disassembly map](../disasm/README.md)
or an ad-hoc `--offset`/`--size`/`--start-addr` range.

The SPU ROM map needs the 4 KiB on-die ROM dump.
It checks the reference fingerprint unless `--allow-unknown` is passed.
The source stays read-only; existing outputs require `--force`.

Pass `--lint` to catch misaligned labels (error) and inline `.byte` runs
in code (warnings). Add `--strict` to fail on warnings too.

## Built-in game list

```sh
python3 tools/a6plus.py games private/flash.u3 --format tsv --output build/games.tsv
```

This decodes the stock menu descriptor table (`0x0f8000`) to JSON or TSV.
Keep generated lists outside Git (for example under `build/`).

## Card inspection

```sh
chdman extractraw -i private/a6plus.chd -o private/card.img
python3 tools/a6plus.py card private/card.img
python3 tools/a6plus.py card private/card.img --path /BACK/CLTNE.JBQ
```

The reader supports FAT16/32, 512-byte sectors and ASCII short paths.
It handles superfloppy images and primary MBR FAT partitions.
Select a known partition with `--start-lba` if detection is ambiguous.

It checks allocation and reports the target file's byte offset.
It does not list games or extract their content.

## ROM injection

```sh
make verify-rom
python3 tools/a6plus.py inject private/card.img \
  --path /BACK/CLTNE.JBQ --rom build/dumper.nes \
  --expect-offset 0x143000 --output private/test-card.img
```

The path and offset describe the [reference slot](../docs/sd-card.md).
Check your own image first. The tool refuses mismatched offsets,
fragmented targets, nonstandard headers and unequal payload geometry.

Only legacy iNES mapper 0 or 4 files and the tester's NES 2.0 header are accepted.
The replacement header must exactly match the original.
The source stays read-only; the output must not already exist.

The tool copies the image and changes only the target payload.
It preserves the header, FAT and directory entries.
It does not check the whole filesystem for cross-linked files.

Use a spare card and back up the console flash before testing.

## Card image builder

```sh
make card
python3 tools/mkcard.py --dumper-slots \
  --rom DMP:build/dumper.nes --rom TST:build/tester.nes \
  --output build/card.img --force
```

`mkcard.py` builds a fresh MBR + FAT16 card image.
It writes content-hashed `/GAMES/<PFX>xxxx.NES` names to bust the `GAMETABL` cache.

Pass `--dumper-slots` to add `/MASKROM.BIN` and `/FLASH.BIN` and patch
any embedded `A6PCFG01` block.
The name hash then also covers the card size and slot layout.

## Console registry

```sh
python3 tools/consoles.py validate
python3 tools/consoles.py scan roms/ --update
python3 tools/consoles.py summary --soc vt369
```

`consoles.py` validates [consoles.json](../docs/consoles.json) and fingerprints
read-only dumps under `roms/<id>/` by VT369/VT4FFX register clusters.
Add `--add` with `--update` to register new subdirectories.

## Tests

```sh
python3 -m unittest discover -s tools -p '*_tests.py'
```

All test fixtures are synthetic. No hardware or stock dumps are required.
