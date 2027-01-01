# Writing documentation

Rules for everyone writing or editing pages under `docs/`.
General repository rules live in [AGENTS.md](../AGENTS.md).

## Audience and self-sufficiency

Target homebrew authors first and hardware hackers second; assume 6502 and NES fluency.
Keep `docs/` self-sufficient as reference and explanation.

- Explain every concept, format and verification status in hardware terms.
- Link standard NES, OneBus or protocol topics to external references (starting with the [NESdev Wiki]).
- Never assume the reader knows `src/`, test-ROM layouts or internal tool names.
- Runnable examples and hardware probes belong in `src/`; link them only as optional reading.
- Keep one concern per page: SoC facts in `docs/`, board facts in `docs/boards/<id>/`.
- Keep VT369 SoC pages free of sibling-chip behavior; isolate VT389 or predecessor notes cleanly.
- Give every board `hardware.md` an `Item | Finding | Evidence` summary table; put flash layouts in `firmware.md`.

## Structure and visual aids

Lead each technical page with the hardware mental model, data format and clean workflow.
Place dump-vs-emulator divergences and open verification items in a bottom `Caveats` or `Verification` section.

- Document binary formats completely to prepare data before link time or modify it at runtime.
- Use GitHub-rendered Mermaid diagrams only for block topology and branching flows, never memory maps.
- Use vertical ASCII memory maps covering the full address space (including unmapped gaps) and backing storage.
- Use short Python pseudocode for deterministic address-translation or bit-composition algorithms.
- Use compact ASCII diagrams for bitfields and byte layouts.
- Use short `ca65` snippets when write order or polling loops matter.

## Symbols, sources and evidence

Define hardware facts once in `hwref/` and explain them in `docs/`.

- Use register and bit names from `hwref/`.
  Use raw addresses only for unmapped ranges or flash offsets.
- When a required hex value has undecoded bit roles, state that explicitly inline.
- Use only the controlled [evidence labels](references.md#evidence) in prose and tables.
- Sanity-check derived claims against hardware architecture and dumps; mark unverified deductions `unconfirmed` in [todo](todo.md).
- Name each source or role on first mention.
  Make every `R`-number a clickable reference link to [sources.toml](../hwref/sources.toml).

## Style and checks

Write short, active, candid sentences that state verified limits alongside unverified ones.
Keep every page passing `checks/cogload.py` and `checks/links.py`.
Split a page by concern rather than loosening checks or compressing prose into cryptic shorthand.

[NESdev Wiki]: https://www.nesdev.org/wiki/Nesdev_Wiki "NESdev Wiki index"
