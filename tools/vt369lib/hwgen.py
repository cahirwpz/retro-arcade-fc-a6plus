"""Render the files generated from hwref/, and compare them with the disk.

  src/inc/regs/*.inc  register addresses for da65 and ca65, and cpu_all.inc
  src/inc/*.inc       ca65 headers with bits, values and presets
memmap.py renders the outputs of hwref/memory.toml, spuisa.py the
SPU macros, and sources.py the list in docs/references.md.
"""

from __future__ import annotations

from pathlib import Path

from vt369lib import REPO_ROOT, memmap, regdb, sources, spuisa

INC_DIR = Path("src/inc")  # below the repository root
GENERATED_PREFIX = "; Generated from hwref/"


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
    lines = [f"{GENERATED_PREFIX}regs/{source} by tools/hwref.py — do not edit."]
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
    lines = [
        f"{GENERATED_PREFIX}regs/{mod.source_name} by tools/hwref.py — do not edit."
    ]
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


def _register_outputs(db: regdb.RegDatabase, inc_dir: Path) -> dict[Path, str]:
    """Render the headers of every register module."""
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
    db: regdb.RegDatabase, root: Path
) -> tuple[dict[Path, str], list[str]]:
    """Render the memory map, checked against the registers; return (files, errors)."""
    memory, errors = memmap.load(root)
    regs = [r for m in db.modules if m.emit_regs_inc for r in m.regs]
    errors += memmap.check_registers(memory, [(r.name, r.bus, r.addr) for r in regs])
    for mod in db.modules:
        for sym in sorted(mod.symbols & memory.symbols(mod.bus)):
            errors.append(f"duplicate symbol {sym!r}: {mod.name}.toml, memory.toml")
    if errors or not memory.regions:
        return {}, errors
    headers = memmap.render_headers(memory, GENERATED_PREFIX)
    outputs = {root / INC_DIR / name: text for name, text in headers.items()}
    page = root / "docs" / "memory-map.md"
    if page.is_file():
        try:
            outputs[page] = memmap.render_doc(memory, page.read_text(encoding="utf-8"))
        except ValueError as exc:
            errors.append(str(exc))
    return outputs, errors


def expected_outputs(root: Path) -> tuple[dict[Path, str], list[str]]:
    """Validate root/hwref and render it; return ({path: text}, errors)."""
    db, errors = regdb.load_all_with_errors(root / regdb.REGS_DIR)
    if errors:
        return {}, errors
    memory, errors = _memory_outputs(db, root)
    ops, op_errors = spuisa.load(root)
    macros = spuisa.render(ops, GENERATED_PREFIX)
    outputs = _register_outputs(db, root / INC_DIR) | memory
    outputs |= {root / INC_DIR / name: text for name, text in macros.items()}
    pages, page_errors = sources.render(root)
    return outputs | pages, errors + op_errors + page_errors


def _is_generated_file(path: Path) -> bool:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return fh.readline().startswith(GENERATED_PREFIX)
    except OSError:
        return False


def check_outputs(root: Path = REPO_ROOT) -> list[str]:
    """Validate hwref/, and that generated files match the disk."""
    expected, problems = expected_outputs(root)
    if problems:
        return problems
    for path, content in sorted(expected.items()):
        if not path.is_file():
            problems.append(f"missing generated file: {path}")
        elif path.read_text(encoding="utf-8") != content:
            problems.append(
                f"stale generated file: {path} (run: python3 tools/hwref.py generate)"
            )
    inc_dir = root / INC_DIR
    for existing in sorted([*inc_dir.glob("*.inc"), *inc_dir.glob("regs/*.inc")]):
        if existing not in expected and _is_generated_file(existing):
            problems.append(f"orphaned generated file: {existing}")
    return problems


def generate_outputs(root: Path = REPO_ROOT) -> tuple[int, list[Path]]:
    """Validate hwref/ and write all generated files."""
    expected, errors = expected_outputs(root)
    if errors:
        raise ValueError("invalid hardware reference:\n  " + "\n  ".join(errors))
    written: list[Path] = []
    for path, content in sorted(expected.items()):
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.is_file() or path.read_text(encoding="utf-8") != content:
            path.write_text(content, encoding="utf-8")
            written.append(path)
    return len(expected), written
