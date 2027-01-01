# References and provenance

This page records the sources for hardware and format claims.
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
| `dump` | Shown by code or data, never run here | A [reference dump](dumps.md) |
| `nes` | Standard NES behavior, assumed to carry over | None |
| `emulator` | Modeled by an emulator only | An emulator from [Sources](#sources) |
| `unconfirmed` | A guess or an old datasheet | None |

- The stronger label wins a conflict, and a mixed entry takes its weakest label.
- A bit takes its register's label unless it carries a weaker one.
- A label may rise when its proof exists.
- It may fall when it was wrong; say why in the commit.

Elsewhere, **strong inference** means several matching clues without confirmation.

## Sources

[sources.toml](../hwref/sources.toml) lists every source by R-number, with links and dates.
That includes the [reference dumps](dumps.md) and the console runs.
Console findings describe the VT369 unless a board page says otherwise.
