---
name: firmware-re
description: >-
  Reverse-engineer VT369 flash firmware using tracked multi-board da65 maps
  and hardware equates. Use when analyzing ROM banks, boot flow, RAM layouts,
  or VT36x registers.
---

# Firmware reverse engineering

Use this workflow to build persistent knowledge across sessions.

## Steps

1. Read [docs/README.md](../../../docs/README.md), [disasm/README.md](../../../disasm/README.md) and `hwref/` first.
2. Render mapped segments once with `tools/disasm.py DUMP --all`, then read or grep `build/disasm/*.s`.
3. Inspect `Lxxxx` targets, RAM buffers and registers without ad-hoc binary scripts.
4. Track active `VT_BASE_LO`/`HI` (8 KiB units) and the window size in `VT_PRG_CTRL`
   before mapping bank numbers.
5. Look for `.byte` lines inside code; they mean a wrong range or label.
6. Cross-check `$20xx` and `$4xxx` registers against [references](../../../docs/references.md).
7. Keep VT369 behavior distinct from NES and VT03 until verified.

## Unmapped regions

Check both direct and indexed 6502 writes (`abs`, `abs,X`, `abs,Y`) before
claiming a register is unused. Confirm raw hits are real code, not tile
or table bytes.

Start a new dump with `tools/survey.py DUMP --view values --reg REG`.
Skip `internal.bin` and SD `.img` files during flash surveys.
Name register values with `tools/hwref.py decode`.

Survey across all available dumps (including `--spu` and `--view unlisted`) before generalizing.
One board's firmware often uses a minority driver pattern.

Use `tools/disasm.py DUMP --offset OFF --size N --start-addr ADDR` (or `--cpu vt3xx_spu`) before adding a `.info` map.

Cross-check emulator models against unpacked NintendulatorNRS source in `.venv/nintendulator/src/`.
Treat gitignored `private/vrt/` PDFs and NintendulatorNRS (`R14`) as hypotheses until verified in dumps.

## Promoting findings

Record confirmed discoveries in their single owner file. After a read-only
question, propose the patch instead of editing silently.
Fold hardware behavior verified in disassembly or `src/` probes into `docs/`, `disasm/` and `hwref/` together.

- Hardware register addresses, bitmasks, values and evidence tags go in `hwref/regs/<concern>.toml`.
  Run `python3 tools/hwref.py generate` instead of editing generated `src/inc/` files.
- Mark dump findings `dump`, cite the dump's R-number and leave out program logic ([reference dumps](../../../docs/references.md#reference-dumps)).
- RAM layouts live only in `disasm/<board>/*_ram.inc` (or `disasm/vt369/` for on-die ROMs).
- Code and data ranges or labels go in `disasm/<board>/<segment>.info`.
- New banks add a `disasm/<board>/<segment>.info` file, whose header says what it shows.
- Shared SoC facts go in `docs/`; board facts go in `docs/boards/<board>/`; open items go in [todo](../../../docs/todo.md).

When a finding changes an earlier claim, search `disasm/` and `docs/`
for stale names or offsets.

## Checks

Never commit raw bytes, generated listings or commercial game names.
Keep an inline `;` comment on every `disasm/*/*.inc` equate; avoid duplicate
labels across `*.inc` and `*.info`.

After editing `hwref/` or maps, run `python3 tools/hwref.py generate`,
re-render with `tools/disasm.py --all`, then run `make check` and `pre-commit`.
