# Reference dumps

Which firmware images back `dump` evidence, and what we record from them.
Private copies stay outside Git; SHA-1 hashes identify each dump.

The A6Plus on-die ROM ([R17]) comes from the owner's console.
Other dumps match hashes in the MAME driver ([R1], read 2026-12-31).

[sources.toml](../hwref/sources.toml) lists each dump with its R-number, board and hash.
Add each new dump there before citing it; its board must appear in [consoles.toml](../hwref/consoles.toml).

## What to record

- **Take:** register roles, bit fields, data formats, memory maps and boot protocols.
- **Leave out:** algorithms, tuning values, art, audio, text and game names.
- **Stock firmware:** Describe its behavior only where homebrew or recovery depends on it.
- **Locations:** Label routines in `disasm/<board>/<segment>.info`, not in these pages.
  Map only routines showing hardware behavior, and commit no disassembly listings.

Mark a role `dump` when code proves it directly, and `unconfirmed` when inferred loosely.
Only a run on the owner's A6Plus console upgrades a claim to `observed`.
Facts unique to other boards stay `dump`.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
