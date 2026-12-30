---
name: firmware-re
description: >-
  Reverse-engineer A6Plus flash firmware using the tracked da65 map and
  hardware equates. Use when analyzing ROM banks, boot flow, RAM layouts,
  or VT36x registers.
---

# Firmware reverse engineering

Use this workflow to build persistent knowledge across sessions.

## Steps

1. Read [disasm/README.md](../../../disasm/README.md) and shared `*.inc` files first.
2. Render target segments with `a6plus disasm` instead of ad-hoc scripts.
3. Inspect unannotated `Lxxxx` targets, RAM buffers and register accesses read-only.
4. Track active `VT_BASE` (`$4161:$4160`, 8 KiB units) and `VT_PRG_SIZE` (`$410B`)
   before mapping bank numbers.
5. Run `a6plus disasm <dump> --all --lint` to flag misaligned labels and inline data.
6. Cross-check `$20xx` and `$4xxx` registers against [references](../../../docs/references.md).
7. Keep VT369 behavior distinct from NES and VT03 until verified.

## Promoting findings

Record confirmed discoveries in their single owner file. After a read-only
question, propose the patch instead of editing silently.

- Hardware register roles with evidence tags go in [hw.inc](../../../disasm/hw.inc).
- RAM layouts live only in `disasm/*_ram.inc`; avoid duplicate Markdown tables.
- Code and data ranges or labels go in `disasm/<segment>.info`.
- New banks add a `disasm/<segment>.info` file and a row in [disasm/README.md](../../../disasm/README.md).
- Confirmed hardware facts go in `docs/`; open questions go in [todo](../../../docs/todo.md).

When a finding changes an earlier claim, search `disasm/` and `docs/`
for stale names or offsets.

## Checks

Never commit raw bytes, generated listings or commercial game names.
Keep an inline `;` comment on every `disasm/*.inc` equate; avoid duplicate
labels across `*.inc` and `*.info`.

After editing maps, re-render with `a6plus disasm --lint`, then run
`make check` and `pre-commit`.
