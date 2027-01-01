# References and provenance

Sources, evidence levels and clean-room dump rules for hardware and format claims.
Baseline 6502 and NES architecture come from the [NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki).
Reference dumps and physical measurements describe different specimens.

## Evidence

Every register, bit, memory region and SPU instruction in `hwref/` carries one of these labels.
Its `proof` lists source numbers, such as `["R16", "R19"]`.
[consoles.toml](../hwref/consoles.toml) labels each console the same way, without `proof`.

**Table 1.** Evidence levels, strongest first

| Label | Meaning | Proof it needs |
| --- | --- | --- |
| `observed` | Seen on the owner's console | A console run |
| `dump` | Shown by code or data, never run here | A [reference dump](#reference-dumps) |
| `nes` | Standard NES behavior, assumed to carry over | None |
| `emulator` | Modeled by an emulator only | An emulator from [Sources](#sources) |
| `unconfirmed` | A guess or an old datasheet | None |

- The stronger label wins a conflict, and a mixed entry takes its weakest label.
- A bit takes its register's label unless it carries a weaker one.
- A label rises when proof exists, and falls when disproved (explain why in the commit).

Elsewhere, **strong inference** means several matching clues without confirmation.

## Sources

[sources.toml](../hwref/sources.toml) lists every source by R-number, with links and dates.
That includes all [reference dumps](#reference-dumps) and console runs.
Console findings describe the VT369 unless a board page says otherwise.

All runs on one console share one source, as each dump has one.
Add new results to its entry instead of a new R-number; another console gets its own.

## Reference dumps

Private dump copies stay outside Git; SHA-1 hashes in [sources.toml](../hwref/sources.toml) identify each image.
The A6Plus on-die ROM ([R17]) comes from the owner's console; other dumps match MAME ([R1], 2026-12-31).
Register every new dump in [sources.toml](../hwref/sources.toml) and its board in [consoles.toml](../hwref/consoles.toml) before citing it.

- **Take:** register roles, bit fields, data formats, memory maps and boot protocols.
- **Leave out:** algorithms, tuning values, art, audio, text and game names.
- **Stock firmware:** Describe behavior only where homebrew or recovery depends on it.
- **Locations:** Label routines in `disasm/<board>/<segment>.info`, not in docs; commit no disassembly listings.

Mark direct code proof `dump` and loose guesses `unconfirmed`.
Only a live console run makes a claim `observed`; facts unique to other boards stay `dump`.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
