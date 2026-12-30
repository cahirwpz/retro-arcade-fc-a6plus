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
4. Cross-check `$20xx` and `$4xxx` registers against [references](../../../docs/references.md).
5. Keep VT369 behavior distinct from NES and VT03 until verified.

## Promoting findings

Record confirmed discoveries in their single owner file. After a read-only
question, propose the patch instead of editing silently.

- Hardware register roles with evidence tags go in [hw.inc](../../../disasm/hw.inc).
- Menu or loader RAM variables go in `disasm/menu_ram.inc` or `disasm/loader_ram.inc`.
- Code and data ranges or labels go in `disasm/<segment>.info`.
- New banks add a `disasm/<segment>.info` file and a row in [disasm/README.md](../../../disasm/README.md).
- Confirmed hardware facts go in `docs/`; open questions go in [todo](../../../docs/todo.md).

## Checks

Never commit raw bytes, generated listings or commercial game names.
Keep an inline `;` comment on every equate in `disasm/*.inc`.
Run `make check` after editing any map, symbol or doc file.
