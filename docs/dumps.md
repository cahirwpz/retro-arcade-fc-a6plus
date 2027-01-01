# Reference dumps

Which firmware images back the `dump` evidence, and what we take from them.
Private copies stay outside Git; SHA-1 identifies each one.

R17 comes from the owner's console.
The rest match hashes in the MAME driver ([R1](references.md#sources), 2026-12-31).

[sources.toml](../hwref/sources.toml) lists each dump with its R-number, board and hash.
Add each new dump there before you cite it; its board must be in [consoles.toml](../hwref/consoles.toml).

## What to record

- **Take:** register roles, bit fields, data formats, memory maps and boot protocols.
- **Leave out:** algorithms, tuning values, art, audio, text and game names.
- **Stock firmware:** Describe its behavior only where homebrew or recovery depends on it.
- **Locations:** Label the routine in `disasm/<board>/<segment>.info`, not in these pages.
  Map only routines that show hardware behavior, and commit no listings.

Mark a role `dump` when the code shows it directly, and `unconfirmed` when you guess it.
Only a run on the owner's console makes it `observed`.
That console is an A6Plus, so facts unique to other boards stay `dump`.
