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

1. Read [docs/README.md](../../../docs/README.md), [disasm/README.md](../../../disasm/README.md) and `regs/*.toml` first.
2. Render mapped segments once with `vt369 disasm`, then read or grep `build/disasm/*.s`.
3. Inspect `Lxxxx` targets, RAM buffers and registers without ad-hoc binary scripts.
4. Track active `VT_BASE_LO`/`HI` (8 KiB units) and the window size in `VT_PRG_CTRL`
   before mapping bank numbers.
5. Run `vt369 disasm <dump> --all --lint` to flag misaligned labels and inline data.
6. Cross-check `$20xx` and `$4xxx` registers against [references](../../../docs/references.md).
7. Keep VT369 behavior distinct from NES and VT03 until verified.

## Unmapped regions

Check both direct and indexed 6502 writes (`abs`, `abs,X`, `abs,Y`) before
claiming a register is unused. Confirm raw hits are real code, not tile
or table bytes.

For multi-entry regions, decode local entry titles with `vt369 games`
into gitignored `build/` files. Use `consoles.py regs` (supports `--reg NAME`
and bitmask decoding) and `tools/regs.py decode` to inspect register values.
Use `vt369 disasm --offset` (auto-reading `opcode_swap`, or `--cpu vt3xx_spu`
for SPU code) before adding a `.info` map.

## Promoting findings

Record confirmed discoveries in their single owner file. After a read-only
question, propose the patch instead of editing silently.

- Hardware register addresses, bitmasks, values and evidence tags go in `regs/<concern>.toml`.
  Run `python3 tools/regs.py generate` instead of editing generated `src/inc/` files.
- Mark dump findings `dump`, cite the dump's R-number and leave out program logic ([dumps](../../../docs/dumps.md)).
- RAM layouts live only in `disasm/<board>/*_ram.inc` (or `disasm/vt369/` for on-die ROMs).
- Code and data ranges or labels go in `disasm/<board>/<segment>.info`.
- New banks add a `disasm/<board>/<segment>.info` file and a row in [disasm/README.md](../../../disasm/README.md).
- Shared SoC facts go in `docs/`; board facts go in `docs/boards/<board>/`; open items go in [todo](../../../docs/todo.md).

When a finding changes an earlier claim, search `disasm/` and `docs/`
for stale names or offsets.

## Checks

Never commit raw bytes, generated listings or commercial game names.
Keep an inline `;` comment on every `disasm/*/*.inc` equate; avoid duplicate
labels across `*.inc` and `*.info`.

After editing `regs/*.toml` or maps, run `python3 tools/regs.py generate`,
re-render with `vt369 disasm --lint`, then run `make check` and `pre-commit`.
