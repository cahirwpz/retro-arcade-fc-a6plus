# Working rules

These rules apply to everyone who changes this repository, human or agent.

## Concerns

**Table 1.** Where each concern lives

| Concern | Owner |
| --- | --- |
| Repository rules | This file, `checks/` |
| Hardware, firmware and formats | [docs/README.md](docs/README.md), `docs/` |
| Hardware registers | `regs/` (SSoT), generated `src/inc/` |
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

Use [dumps](docs/dumps.md#what-to-record) only to learn the hardware. Never record
a commercial program's algorithms, tuning values or data.

## Evidence and writing

- Each fact has one owner page; other pages link to it.
- When a finding changes, update its owner and search docs for stale values.
- Separate console observations, dumps and guesses with [evidence labels](docs/references.md#evidence).
- Cite each source by R-number, with its date, revision or hash.
- Number tables and put a caption directly above.
- Write short, active sentences; split documents instead of loosening checks.

Keep open questions only in [todo](docs/todo.md); move results to the owner page.

Consult `docs/` and existing analysis maps before inspecting raw dumps.
Fold verified ranges, labels, RAM layouts and register roles back into their owner files.
After read-only questions, propose those updates rather than editing silently.

## Documentation

- Target homebrew authors first and hardware hackers second; assume 6502/NES fluency.
- Lead with hardware mental models, memory/data formats and workflows over dry register lists.
- Use register and bit names from `regs/`, never addresses.
- Define registers in `regs/<concern>.toml` and regenerate `src/inc/` via `tools/regs.py`; keep RAM in `disasm/*/*_ram.inc`.
- Keep one concern per page: SoC facts in `docs/*.md`, board and firmware facts in `docs/boards/<id>/`.
- Write candidly: state verified vs. unverified limits and help newcomers.

## Tools and checks

Use Python's standard library for host tools. Run `source ./activate` in
new shells and keep setup in `.venv` without `sudo`.

Use repo tools and generated outputs before writing ad-hoc scripts.
When a raw-dump query repeats, propose extending the tool or map.

Use ca65 and ld65 for clean-room 6502 code. Do not assume NES mapper behavior
equals VT369 behavior.

Run `make check` and keep `pre-commit` hooks green before committing.
Test each format and each refusal with synthetic data.

Never modify a source dump or a physical card from a host tool.
Pin external setup dependencies.

Keep diffs minimal, avoid unrequested features and split commits by concern.
When presenting options, state pros and cons and mark the cleanest choice.

Commit only with the user's approval. Never push without being asked.
