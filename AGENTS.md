# Working rules

These rules apply to everyone who changes this repository, human or agent.

## Concerns

**Table 1.** Where each concern lives

| Concern | Owner |
| --- | --- |
| Repository rules | This file, `checks/` |
| Hardware and file formats | [docs/README.md](docs/README.md) |
| Disassembly maps | [disasm/README.md](disasm/README.md), `disasm/` |
| Host tools | [tools/README.md](tools/README.md), docstrings |
| Console code | [src/README.md](src/README.md), `src/` |
| Environment | `activate`, `setup/`, `requirements.txt`, `Makefile` |
| CI checks | `.github/workflows/`, `.pre-commit-config.yaml`, `ruff.toml` |
| Open questions | [docs/todo.md](docs/todo.md) |

## Scope

Never commit firmware, dumps, extracted files, commercial game names,
artwork, audio, vendor SDKs or serials. Treat the retail PCB as IP.
Commit no photos, layouts, schematics, BOMs or designator/trace maps.

Keep private inputs outside Git or in gitignored directories. Unit tests
use synthetic fixtures only. Do not copy external source code without
checking its license.

## Evidence and writing

- Each fact has one owner page; other pages link to it.
- Separate local observations, reference dumps and inferences.
- Use the evidence labels in [references](docs/references.md).
- State the source and date or revision of each external finding.
- Number tables and put a caption immediately above each table.
- Write short, active sentences; split documents instead of loosening checks.
- Keep open questions in [todo](docs/todo.md).

Consult existing analysis maps before inspecting raw dumps. Fold verified
ranges, labels, RAM layouts and register roles back into their owner files.
After read-only questions, propose those updates rather than editing silently.

## Tools and checks

Use Python's standard library for host tools. Keep setup in `.venv`.

Use ca65 and ld65 for original 6502 code. Do not assume NES mapper behavior
equals VT369 behavior.

Run `make check` before committing. Test each format and each refusal
with synthetic data.

Never modify a source dump or a physical card
from a host tool. Pin external setup dependencies.

Keep diffs minimal. State the trade-offs of proposed options.

Commit only with the user's approval. Never push without being asked.
