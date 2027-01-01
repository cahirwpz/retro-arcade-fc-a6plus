"""Render the files generated from regs/*.toml, and compare them with the disk.

  src/inc/regs/*.inc  register addresses for da65 and ca65, and cpu_all.inc
  src/inc/*.inc       ca65 headers with bits, values and presets
memmap.py renders the outputs of regs/memory.toml.
"""

from __future__ import annotations

from pathlib import Path

from vt369lib import REPO_ROOT, memmap, regdb

DEFAULT_INC_DIR = REPO_ROOT / "src" / "inc"
GENERATED_PREFIX = "; Generated from regs/"


def _align_equates(rows: list[tuple[str, str, str]]) -> list[str]:
    if not rows:
        return []
    name_w = max(len(r[0]) for r in rows)
    val_w = max(len(r[1]) for r in rows)
    return [
        f"{n:<{name_w}} = {v:<{val_w}} ; {d}" if d else f"{n:<{name_w}} = {v}"
        for n, v, d in rows
    ]


def _render_addr_file(
    source: str,
    comments: tuple[str, ...],
    regs: list[regdb.RegisterSpec],
) -> str:
    lines = [f"{GENERATED_PREFIX}{source} by tools/regs.py — do not edit."]
    lines.extend(f"; {line}" if line else ";" for line in comments)
    lines.append("")
    rows = [
        (r.name, f"${r.addr:04X}", r.desc) for r in sorted(regs, key=lambda r: r.addr)
    ]
    lines.extend(_align_equates(rows))
    return "\n".join(lines) + "\n"


def _append_block(lines: list[str], block: regdb.BlockSpec) -> None:
    if not block.rows:
        return
    lines.extend(["", f"; --- {block.title} ---"])
    lines.extend(f"; {line}" if line else ";" for line in block.note)
    lines.extend(_align_equates(list(block.rows)))


def render_ca65_inc(mod: regdb.ModuleSpec) -> str:
    """Render a guarded ca65 header with bitmasks, presets, and module constants."""
    guard = f"__{mod.inc_name.upper()}_INC__"
    lines = [f"{GENERATED_PREFIX}{mod.source_name} by tools/regs.py — do not edit."]
    lines.extend(f"; {line}" if line else ";" for line in mod.header)
    lines.extend(["", f".ifndef {guard}", f"{guard} = 1"])

    if mod.emit_regs_inc:
        lines.extend(["", f'.include "regs/{mod.name}.inc"'])
    else:
        port_rows = tuple(
            (r.name, f"${r.addr:04X}", r.desc)
            for r in sorted(mod.regs, key=lambda r: r.addr)
        )
        _append_block(
            lines, regdb.BlockSpec(f"{mod.name.upper()} write ports", (), port_rows)
        )

    for blk in mod.shared_fields.values():
        _append_block(lines, blk)
    for reg in mod.regs:
        rows = tuple(regdb.field_rows(reg.fields, reg.presets))
        _append_block(
            lines, regdb.BlockSpec(f"{reg.name} (${reg.addr:04X})", reg.note, rows)
        )
    for sec in mod.sections:
        _append_block(lines, sec)

    lines.extend(["", ".endif", ""])
    return "\n".join(lines)


def expected_outputs(
    db: regdb.RegDatabase, inc_dir: Path = DEFAULT_INC_DIR
) -> dict[Path, str]:
    """Return a map of generated output Path -> expected UTF-8 content."""
    outputs: dict[Path, str] = {}
    regs_inc_dir = inc_dir / "regs"
    asminc_note = (
        "Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.",
    )
    cpu_regs: list[regdb.RegisterSpec] = []
    for mod in db.modules:
        if mod.emit_regs_inc:
            comments = asminc_note + (mod.regs_header or mod.header)
            outputs[regs_inc_dir / f"{mod.name}.inc"] = _render_addr_file(
                mod.source_name, comments, list(mod.regs)
            )
            if mod.bus == "cpu":
                cpu_regs.extend(mod.regs)
        outputs[inc_dir / f"{mod.inc_name}.inc"] = render_ca65_inc(mod)
    if cpu_regs:
        outputs[regs_inc_dir / "cpu_all.inc"] = _render_addr_file(
            "*.toml",
            ("Aggregate main-CPU register addresses for da65 ASMINC.",),
            cpu_regs,
        )
    return outputs


def _memory_outputs(
    db: regdb.RegDatabase, regs_dir: Path, inc_dir: Path
) -> tuple[dict[Path, str], list[str]]:
    """Render the memory map, checked against the registers; return (files, errors)."""
    root = regs_dir.parent
    memory, errors = memmap.load(root)
    regs = [r for m in db.modules if m.emit_regs_inc for r in m.regs]
    errors += memmap.check_registers(memory, [(r.name, r.bus, r.addr) for r in regs])
    for mod in db.modules:
        for sym in sorted(mod.symbols & memory.symbols(mod.bus)):
            errors.append(f"duplicate symbol {sym!r}: {mod.name}.toml, memory.toml")
    if errors or not memory.regions:
        return {}, errors
    headers = memmap.render_headers(memory, GENERATED_PREFIX)
    outputs = {inc_dir / name: text for name, text in headers.items()}
    page = root / "docs" / "memory-map.md"
    if page.is_file():
        try:
            outputs[page] = memmap.render_doc(memory, page.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(str(exc))
    return outputs, errors


def _is_generated_file(path: Path) -> bool:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return fh.readline().startswith(GENERATED_PREFIX)
    except OSError:
        return False


def check_outputs(
    regs_dir: Path = regdb.DEFAULT_REGS_DIR,
    inc_dir: Path = DEFAULT_INC_DIR,
) -> list[str]:
    """Validate regs/*.toml, and that generated files match disk."""
    db, errors = regdb.load_all_with_errors(regs_dir)
    if errors:
        return errors
    expected = expected_outputs(db, inc_dir)
    memory, problems = _memory_outputs(db, regs_dir, inc_dir)
    if problems:
        return problems
    expected |= memory
    for path, content in sorted(expected.items()):
        if not path.is_file():
            problems.append(f"missing generated file: {path}")
        elif path.read_text(encoding="utf-8") != content:
            problems.append(
                f"stale generated file: {path} (run: python3 tools/regs.py generate)"
            )
    for scan_dir in (inc_dir, inc_dir / "regs"):
        if scan_dir.is_dir():
            for existing in sorted(scan_dir.glob("*.inc")):
                if existing not in expected and _is_generated_file(existing):
                    problems.append(f"orphaned generated file: {existing}")
    return problems


def generate_outputs(
    regs_dir: Path = regdb.DEFAULT_REGS_DIR,
    inc_dir: Path = DEFAULT_INC_DIR,
) -> tuple[int, list[Path]]:
    """Validate regs/*.toml and write all generated files."""
    db = regdb.load_all(regs_dir)
    expected = expected_outputs(db, inc_dir)
    memory, errors = _memory_outputs(db, regs_dir, inc_dir)
    if errors:
        raise ValueError("invalid memory map:\n  " + "\n  ".join(errors))
    expected |= memory
    written: list[Path] = []
    for path, content in sorted(expected.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            written.append(path)
    return len(expected), written
