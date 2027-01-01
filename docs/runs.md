# Console runs

Which runs on the owner's console back the `observed` [evidence](references.md#evidence).
The console is an A6Plus; its findings describe the VT369 unless a board page says otherwise.

<!-- begin generated from hwref/sources.toml: runs -->

**Table 1.** Runs cited as sources

| Ref | Date | Program | What it showed |
| --- | --- | --- | --- |
| R27 | 2026-12-30 | `dumper` | PRG banking, flash reads, on-die ROM, SD commands and sector DMA |
| R28 | 2026-12-31 | `dumper` | GPIO and pin-mux during the I²C probe, full flash dump |
| R29 | 2026-12-31 | `tester` test 2 | 3× CPU speed; no ROM in `VT_WRAM` with the setting tried |
| R30 | 2026-12-31 | `tester` test 8 | SPU start, vectors, private and shared RAM |
| R31 | 2026-12-31 | `tester` test 9 | SPU timer clock, summer, ADPCM decoder and `spu_bra` |
| R32 | 2026-12-30 | Stock firmware | Starts ROMs from `/GAMES` with code in the upper half of `VT_RAM` |

<!-- end generated from hwref/sources.toml: runs -->

Dates are those of the commits that recorded the results.
Add each new run to [sources.toml](../hwref/sources.toml) before you cite it, then run `make hwref`.
