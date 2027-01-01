# Working rules

These rules apply to every contributor, human or agent.

## Concerns

**Table 1.** Where each concern lives

| Concern | Owner |
| --- | --- |
| Repository rules | This file, `checks/` |
| Hardware, firmware and formats | [docs/README.md](docs/README.md), `docs/` |
| Hardware facts | `hwref/` (`make hwref`) |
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

Keep private inputs outside Git or in gitignored directories. Do not copy
external source code without checking its license.

Use [dumps](docs/dumps.md#what-to-record) only to learn the hardware. Never record
a commercial program's algorithms, tuning values or data.

## One source per fact

- Define each fact once; generate or link every other copy.
- Keep data in `hwref/`, `docs/consoles.json` or `disasm/`, never in code or hand-written tables.
- Never edit generated files or parse Markdown as data.
- Data files describe hardware, not tool settings.
- Put firmware locations in `.info` maps and RAM in `*_ram.inc`, not in docs.
- Extend a shared module before repeating its logic.
- Back rules with checks where possible.

## Evidence and writing

- When a finding changes, search for stale values.
- Label each finding with its [evidence](docs/references.md#evidence).
- Cite sources by R-number from `hwref/sources.toml`.
- Write short, active sentences; split documents instead of loosening checks.

Keep open questions only in [todo](docs/todo.md); move results to the owner page.

Consult `docs/` and `disasm/` before inspecting raw dumps.
Fold verified findings back into their owner files.
After read-only questions, propose those updates rather than editing silently.

## Documentation

- Target homebrew authors first and hardware hackers second; assume 6502/NES fluency.
- Lead with hardware mental models, memory/data formats and workflows over dry register lists.
- Use register and bit names from `hwref/`, never addresses.
- Keep one concern per page: SoC facts in `docs/*.md`, board and firmware facts in `docs/boards/<id>/`.
- Write candidly and help newcomers.

## Tools and checks

Use Python's standard library for host tools. Run `source ./activate` in
new shells and keep setup in `.venv` without `sudo`.

Use repo tools before writing ad-hoc scripts.
When a raw-dump query repeats, propose extending the tool or map.

Use ca65 and ld65 for clean-room 6502 code. Do not assume NES mapper behavior
equals VT369 behavior.

Run `make check` and keep `pre-commit` hooks green before committing.
Test each format and each refusal, with synthetic data only.

Never modify a source dump or a physical card from a host tool.
Pin external setup dependencies.

Keep diffs minimal, avoid unrequested features and split commits by concern.
When presenting options, state pros and cons and mark the cleanest choice.

Commit only with the user's approval. Never push without being asked.
