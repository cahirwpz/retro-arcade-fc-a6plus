# Reference dumps

Which firmware images back the `dump` evidence, and what we take from them.
Private copies stay outside Git; SHA-1 identifies each one.

R17 comes from the owner's console.
The rest match hashes in the MAME driver ([R1](references.md#sources), 2026-12-31).

<!-- begin generated from hwref/sources.toml: dumps -->

**Table 1.** Dumps cited as sources

| Ref | Board | SoC | Part | Size | SHA-1 |
| --- | --- | --- | --- | --- | --- |
| R16 | `a6plus` | VT369 | Flash | 8 MiB | `eed64d7b022a1274892992ec53d41f189679ebd3` |
| R17 | `a6plus` | VT369 | On-die ROM | 4 KiB | `eb2a0d4c79dc4c31bffed9ecdf0954765c19e9b1` |
| R18 | `gb50_150` | VT369 | Flash | 16 MiB | `6c5e09fadb14e99e6db8c316026d124326a90557` |
| R19 | `240in1ar` | VT369 | Flash | 128 MiB | `0fff7d3461ff620c5b5e43f54f9e7badd089b951` |
| R20 | `36pcase` | VT369 | Flash | 2 MiB | `1028656530e411607ffa3b63788b42e41bf971d7` |
| R21 | `rtvgc300` | VT389 | Flash | 128 MiB | `39ad63220ddd72c5a77f125614efa77501efe59f` |
| R22 | `denv150` | VT369 | Flash | 16 MiB | `b0039945ce44a52ea224ab736d5f3c6980409b5d` |
| R23 | `lpgm240` | VT369 | Flash | 8 MiB | `36ff137068ea56b4679c2db386ac0067de0a9eaf` |
| R24 | `hkb502` | VT369 | Flash | 4 MiB | `64b0c20592f38928b3a639fa42b468ff09664808` |
| R25 | `unk128vt` | VT369 | Flash | 4 MiB | `80b25e374a097d1b9380b7e64013d7ac0d5aa2ca` |
| R26 | `gbox2020` | VT4FFX | Flash | 16 MiB | `9b272daccd8fe244c910f031466a4fedd83d5236` |

<!-- end generated from hwref/sources.toml: dumps -->

The table comes from [sources.toml](../hwref/sources.toml); [consoles.json](consoles.json) describes the boards.
Add a dump to the first and run `make hwref`.

## What to record

- **Take:** register roles, bit fields, data formats, memory maps and boot protocols.
- **Leave out:** algorithms, tuning values, art, audio, text and game names.
- **Stock firmware:** Describe its behavior only where homebrew or recovery depends on it.
- **Locations:** Label the routine in `disasm/<board>/<segment>.info`, not in these pages.
  Map only routines that show hardware behavior, and commit no listings.

Mark a role `dump` when the code shows it directly, and `unconfirmed` when you guess it.
Only a run on the owner's console makes it `observed`.
That console is an A6Plus, so facts unique to other boards stay `dump`.
