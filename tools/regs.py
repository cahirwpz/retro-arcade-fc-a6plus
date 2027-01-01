#!/usr/bin/env python3
"""Validate regs/*.toml, generate ca65/da65 .inc headers, and decode register values.

Subcommands:
  generate  Render src/inc/regs/*.inc, src/inc/regs/cpu_all.inc, and src/inc/*.inc
            from regs/*.toml, and the memory map from regs/memory.toml (memmap.py).
  check     Validate regs/*.toml and verify all generated .inc files are up to date.
  decode    Decode an 8-bit register value using bitmasks from regs/*.toml.
"""

from __future__ import annotations

import argparse
import ast
import re
import sys
import tomllib
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import memmap
from levels import LEVELS, Claim

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_REGS_DIR = REPO_ROOT / "regs"
DEFAULT_INC_DIR = REPO_ROOT / "src" / "inc"
# 2: evidence needs proof, and fields may carry their own evidence.
SCHEMA_VERSION = 2
GENERATED_PREFIX = "; Generated from regs/"

VALID_BUSES = frozenset({"cpu", "spu"})
VALID_ACCESS = frozenset({"R", "W", "RW", "W1C", "W_TRIG"})
VALID_FIELD_FORMATS = frozenset({"bin8", "hex8"})
VALID_CONST_FORMATS = frozenset({"bin8", "hex8", "hex16", "dec"})

TOP_KEYS = frozenset(
    {
        "schema_version",
        "module",
        "bus",
        "emit_regs_inc",
        "inc_name",
        "header",
        "regs_header",
        "shared_fields",
        "reg",
        "sections",
    }
)
REG_KEYS = frozenset(
    {
        "addr",
        "access",
        "evidence",
        "proof",
        "downgrade",
        "desc",
        "note",
        "groups",
        "context_groups",
        "use_fields",
        "fields",
        "presets",
    }
)
FIELD_KEYS = frozenset({"mask", "name", "mask_name", "desc", "format", "values"})
CLAIM_KEYS = frozenset({"evidence", "proof", "downgrade"})
VALUE_KEYS = frozenset({"name", "value", "desc"})
PRESET_KEYS = frozenset({"name", "expr", "desc"})
SHARED_KEYS = frozenset({"title", "note", "fields", "presets"})
SECTION_KEYS = frozenset({"title", "note", "consts"})
CONST_KEYS = frozenset({"name", "value", "expr", "format", "desc"})

IDENT_RE = re.compile(r"^[A-Z][A-Z0-9_]*$")
MODULE_RE = re.compile(r"^[a-z][a-z0-9_]*$")

_EXPR_NODES = (
    *(ast.Name, ast.Load, ast.BinOp, ast.BitOr, ast.BitAnd),
    *(ast.LShift, ast.RShift, ast.Add, ast.Sub, ast.Mult),
)


@dataclass(frozen=True)
class FieldSpec:
    mask: int
    name: str = ""
    mask_name: str = ""
    desc: str = ""
    fmt: str = ""
    values: tuple[tuple[str, int, str], ...] = ()  # (name, val, desc)
    claim: Claim | None = None  # None: the label of the register applies


@dataclass(frozen=True)
class BlockSpec:
    title: str
    note: tuple[str, ...]
    rows: tuple[tuple[str, str, str], ...]  # (name, rendered_value, desc)
    fields: tuple[FieldSpec, ...] = ()


@dataclass(frozen=True)
class RegisterSpec:
    name: str
    module: str
    bus: str
    addr: int
    access: str
    claim: Claim
    desc: str
    note: tuple[str, ...]
    groups: tuple[str, ...]
    context_groups: tuple[str, ...]
    use_fields: tuple[str, ...]
    fields: tuple[FieldSpec, ...]
    presets: tuple[tuple[str, str, str], ...]  # (name, expr, desc)

    @property
    def evidence(self) -> str:
        return self.claim.evidence


@dataclass(frozen=True)
class ModuleSpec:
    name: str
    source_name: str
    bus: str
    emit_regs_inc: bool
    inc_name: str
    header: tuple[str, ...]
    regs_header: tuple[str, ...]
    shared_fields: dict[str, BlockSpec]
    regs: tuple[RegisterSpec, ...]
    sections: tuple[BlockSpec, ...]
    symbols: set[str]


@dataclass(frozen=True)
class RegDatabase:
    modules: tuple[ModuleSpec, ...]
    by_name: dict[str, RegisterSpec]
    by_bus_addr: dict[tuple[str, int], RegisterSpec]
    modules_by_name: dict[str, ModuleSpec]


def _is_int(val: object) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _format_ca65_int(value: int, fmt: str) -> str:
    if fmt == "bin8":
        return f"%{value:08b}"
    if fmt == "dec":
        return str(value)
    if fmt == "hex16" or (not fmt and value > 0xFF):
        return f"${value:04X}"
    return f"${value:02X}"


def _check_expr(expr: str, known: set[str]) -> None:
    """Check syntax and symbols only: ca65 has its own operator precedence."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as exc:
        raise ValueError(f"invalid expression {expr!r}: {exc.msg}") from exc
    for node in ast.walk(tree.body):
        if isinstance(node, ast.Name) and node.id not in known:
            raise ValueError(f"unknown symbol {node.id!r} in expression {expr!r}")
        is_int = isinstance(node, ast.Constant) and _is_int(node.value)
        if not is_int and not isinstance(node, _EXPR_NODES):
            raise ValueError(f"unsupported syntax in expression {expr!r}")


class _Parser:
    """Collect schema errors while parsing a single regs/<module>.toml file."""

    def __init__(self, errors: list[str]) -> None:
        self.errors = errors
        self.symbols: set[str] = set()

    def _err(self, ctx: str, msg: str) -> None:
        self.errors.append(f"{ctx}: {msg}")

    def _check_table(
        self, obj: object, allowed: frozenset[str], ctx: str
    ) -> dict | None:
        if not isinstance(obj, dict):
            self._err(ctx, "must be a table")
            return None
        extra = sorted(set(obj) - allowed)
        if extra:
            self._err(ctx, f"unexpected keys {extra}")
        return obj

    def _str(self, val: object, ctx: str, *, required: bool = False) -> str:
        if not isinstance(val, str) or (required and not val.strip()):
            self._err(
                ctx, "must be a non-empty string" if required else "must be a string"
            )
            return ""
        return val

    def _ident(self, val: object, ctx: str, *, optional: bool = False) -> str:
        if optional and val == "":
            return ""
        if not isinstance(val, str) or not IDENT_RE.fullmatch(val):
            self._err(ctx, f"invalid identifier {val!r}")
            return ""
        return val

    def _str_list(self, val: object, ctx: str) -> tuple[str, ...]:
        if val is None:
            return ()
        if isinstance(val, list) and all(isinstance(x, str) and x.strip() for x in val):
            return tuple(val)
        self._err(ctx, "must be a list of non-empty strings")
        return ()

    def _lines(self, val: object, ctx: str) -> tuple[str, ...]:
        if val is None:
            return ()
        if isinstance(val, str):
            return tuple(val.splitlines())
        if isinstance(val, list) and all(isinstance(x, str) for x in val):
            return tuple(val)
        self._err(ctx, "must be a string or list of strings")
        return ()

    def _add_sym(self, name: str, ctx: str) -> None:
        if name in self.symbols:
            self._err(ctx, f"duplicate symbol {name!r}")
        elif name:
            self.symbols.add(name)

    def _format(self, tbl: dict, allowed: frozenset[str], ctx: str) -> str:
        fmt = tbl.get("format", "")
        if fmt and fmt not in allowed:
            self._err(ctx, f"invalid format {fmt!r}")
            return ""
        return fmt

    def _items(
        self,
        raw: object,
        keys: frozenset[str],
        ctx: str,
        *,
        nonempty: bool = False,
    ) -> Iterator[tuple[str, dict]]:
        """Yield (context, table) for each well-formed entry of an optional list."""
        if raw is None:
            return
        if not isinstance(raw, list) or (nonempty and not raw):
            self._err(ctx, f"must be a {'non-empty ' if nonempty else ''}list")
            return
        for idx, item in enumerate(raw):
            tbl = self._check_table(item, keys, f"{ctx}[{idx}]")
            if tbl is not None:
                yield f"{ctx}[{idx}]", tbl

    def _claim(self, tbl: dict, ctx: str, desc: str) -> Claim | None:
        """Parse evidence, proof and downgrade; None without an evidence label."""
        proof = self._str_list(tbl.get("proof"), f"{ctx}.proof")
        downgrade = self._str(tbl.get("downgrade", ""), f"{ctx}.downgrade")
        level = tbl.get("evidence")
        if level is None and (proof or downgrade):
            self._err(ctx, "proof and downgrade need an evidence label")
        if level is None:
            return None
        if level not in LEVELS:
            self._err(ctx, f"invalid evidence {level!r}")
            level = "unconfirmed"
        return Claim(level, proof, downgrade, desc)

    def _parse_fields(
        self, raw: object, ctx: str, *, check_overlap: bool = True
    ) -> tuple[FieldSpec, ...]:
        out: list[FieldSpec] = []
        used = 0
        for fctx, tbl in self._items(raw, FIELD_KEYS | CLAIM_KEYS, f"{ctx}.fields"):
            mask = tbl.get("mask")
            if not _is_int(mask) or not 1 <= mask <= 0xFF:
                self._err(fctx, f"mask must be integer 0x01..0xFF, got {mask!r}")
                continue
            if check_overlap and (used & mask):
                self._err(fctx, f"mask 0x{mask:02X} overlaps earlier bits 0x{used:02X}")
            used |= mask

            name = self._ident(tbl.get("name", ""), f"{fctx}.name", optional=True)
            mask_name = self._ident(
                tbl.get("mask_name", ""), f"{fctx}.mask_name", optional=True
            )
            desc = self._str(tbl.get("desc", ""), f"{fctx}.desc")
            fmt = self._format(tbl, VALID_FIELD_FORMATS, fctx)

            vals = self._parse_values(tbl.get("values"), mask, fctx)
            if not (name or mask_name or vals):
                self._err(fctx, "field must define name, mask_name, or values")
            self._add_sym(name, fctx)
            self._add_sym(mask_name, fctx)
            claim = self._claim(tbl, fctx, desc)
            out.append(FieldSpec(mask, name, mask_name, desc, fmt, vals, claim))
        return tuple(out)

    def _parse_values(
        self, raw: object, mask: int, fctx: str
    ) -> tuple[tuple[str, int, str], ...]:
        parsed: list[tuple[str, int, str]] = []
        seen_vals: set[int] = set()
        for vctx, tbl in self._items(raw, VALUE_KEYS, f"{fctx}.values", nonempty=True):
            vname = self._ident(tbl.get("name", ""), f"{vctx}.name")
            vval = tbl.get("value")
            if not vname:
                continue
            if not _is_int(vval) or not 0 <= vval <= 0xFF:
                self._err(vctx, f"value must be integer 0x00..0xFF, got {vval!r}")
                continue
            if vval & ~mask:
                self._err(
                    vctx,
                    f"({vname}) value 0x{vval:02X} has bits outside mask 0x{mask:02X}",
                )
                continue
            if vval in seen_vals:
                self._err(vctx, f"({vname}) duplicate value 0x{vval:02X}")
                continue
            seen_vals.add(vval)
            vdesc = self._str(tbl.get("desc", ""), f"{vctx}.desc")
            self._add_sym(vname, vctx)
            parsed.append((vname, vval, vdesc))
        return tuple(parsed)

    def _parse_presets(self, raw: object, ctx: str) -> tuple[tuple[str, str, str], ...]:
        out: list[tuple[str, str, str]] = []
        for pctx, tbl in self._items(raw, PRESET_KEYS, f"{ctx}.presets"):
            pname = self._ident(tbl.get("name", ""), f"{pctx}.name")
            pexpr = tbl.get("expr")
            if not pname:
                continue
            if (
                isinstance(pexpr, list)
                and pexpr
                and all(isinstance(x, str) for x in pexpr)
            ):
                expr_str = " | ".join(pexpr)
            elif isinstance(pexpr, str) and pexpr.strip():
                expr_str = pexpr.strip()
            else:
                self._err(pctx, "expr must be a non-empty string or symbol list")
                continue
            pdesc = self._str(tbl.get("desc", ""), f"{pctx}.desc")
            try:
                _check_expr(expr_str, self.symbols)
            except ValueError as exc:
                self._err(pctx, str(exc))
                continue
            self._add_sym(pname, pctx)
            out.append((pname, expr_str, pdesc))
        return tuple(out)

    def parse_module(self, path: Path) -> ModuleSpec | None:
        try:
            doc = tomllib.loads(path.read_text(encoding="utf-8"))
        except (OSError, tomllib.TOMLDecodeError) as exc:
            self._err(path.name, f"failed to parse TOML: {exc}")
            return None

        self._check_table(doc, TOP_KEYS, path.name)
        if doc.get("schema_version") != SCHEMA_VERSION:
            self._err(path.name, f"schema_version must be {SCHEMA_VERSION}")

        mod_name = doc.get("module")
        if not isinstance(mod_name, str) or not MODULE_RE.fullmatch(mod_name):
            self._err(path.name, f"invalid module name {mod_name!r}")
            return None
        if mod_name != path.stem:
            self._err(
                path.name, f"module {mod_name!r} does not match filename {path.stem!r}"
            )

        bus = doc.get("bus", "cpu")
        if bus not in VALID_BUSES:
            self._err(path.name, f"invalid bus {bus!r}")
            bus = "cpu"

        emit_regs_inc = doc.get("emit_regs_inc", True)
        if not isinstance(emit_regs_inc, bool):
            self._err(path.name, "emit_regs_inc must be boolean")
            emit_regs_inc = True

        inc_name = doc.get("inc_name", mod_name)
        if not isinstance(inc_name, str) or not MODULE_RE.fullmatch(inc_name):
            self._err(path.name, f"invalid inc_name {inc_name!r}")
            inc_name = mod_name

        header = self._lines(doc.get("header"), f"{path.name}.header")
        regs_header = self._lines(doc.get("regs_header"), f"{path.name}.regs_header")
        shared = self._parse_shared(doc.get("shared_fields"), path.name)
        regs = self._parse_regs(
            doc.get("reg"), path.name, mod_name, bus, emit_regs_inc, shared
        )
        sections = self._parse_sections(doc.get("sections"), path.name)
        return ModuleSpec(
            name=mod_name,
            source_name=path.name,
            bus=bus,
            emit_regs_inc=emit_regs_inc,
            inc_name=inc_name,
            header=header,
            regs_header=regs_header,
            shared_fields=shared,
            regs=regs,
            sections=sections,
            symbols=self.symbols,
        )

    def _parse_shared(self, raw: object, fname: str) -> dict[str, BlockSpec]:
        if raw is None:
            return {}
        if not isinstance(raw, dict):
            self._err(f"{fname}.shared_fields", "must be a table")
            return {}
        out: dict[str, BlockSpec] = {}
        for skey, sbody in raw.items():
            sctx = f"{fname}.shared_fields.{skey}"
            tbl = self._check_table(sbody, SHARED_KEYS, sctx)
            if tbl is None:
                continue
            title = (
                self._str(tbl.get("title", ""), f"{sctx}.title", required=True) or skey
            )
            note = self._lines(tbl.get("note"), f"{sctx}.note")
            fields = self._parse_fields(tbl.get("fields"), sctx, check_overlap=False)
            presets = self._parse_presets(tbl.get("presets"), sctx)
            out[skey] = BlockSpec(
                title, note, tuple(_field_rows(fields, presets)), fields
            )
        return out

    def _parse_regs(
        self,
        raw: object,
        fname: str,
        mod_name: str,
        bus: str,
        emit_regs_inc: bool,
        shared: dict[str, BlockSpec],
    ) -> tuple[RegisterSpec, ...]:
        if not isinstance(raw, dict) or not raw:
            self._err(fname, "reg must be a non-empty table")
            return ()
        out: list[RegisterSpec] = []
        for rname, rbody in raw.items():
            rctx = f"{fname}.reg.{rname}"
            if not self._ident(rname, rctx):
                continue
            tbl = self._check_table(rbody, REG_KEYS, rctx)
            if tbl is None:
                continue
            addr = tbl.get("addr")
            if not _is_int(addr) or not 0 <= addr <= 0xFFFF:
                self._err(rctx, f"addr must be integer 0x0000..0xFFFF, got {addr!r}")
                continue
            access = tbl.get("access")
            if access not in VALID_ACCESS:
                self._err(rctx, f"invalid access {access!r}")
                access = "RW"
            desc = self._str(
                tbl.get("desc", ""), f"{rctx}.desc", required=emit_regs_inc
            )
            claim = self._claim(tbl, rctx, desc)
            if claim is None:
                self._err(rctx, "missing evidence")
                claim = Claim("unconfirmed")
            note = self._lines(tbl.get("note"), f"{rctx}.note")
            groups = self._str_list(tbl.get("groups"), f"{rctx}.groups")
            ctx_groups = self._str_list(
                tbl.get("context_groups"), f"{rctx}.context_groups"
            )
            use_fields = self._str_list(tbl.get("use_fields"), f"{rctx}.use_fields")
            for u in use_fields:
                if u not in shared:
                    self._err(f"{rctx}.use_fields", f"unknown shared field {u!r}")
            self._add_sym(rname, rctx)
            fields = self._parse_fields(tbl.get("fields"), rctx)
            presets = self._parse_presets(tbl.get("presets"), rctx)
            out.append(
                RegisterSpec(
                    name=rname,
                    module=mod_name,
                    bus=bus,
                    addr=addr,
                    access=access,
                    claim=claim,
                    desc=desc,
                    note=note,
                    groups=groups,
                    context_groups=ctx_groups,
                    use_fields=use_fields,
                    fields=fields,
                    presets=presets,
                )
            )
        return tuple(out)

    def _parse_sections(self, raw: object, fname: str) -> tuple[BlockSpec, ...]:
        out: list[BlockSpec] = []
        for sctx, tbl in self._items(raw, SECTION_KEYS, f"{fname}.sections"):
            title = self._str(tbl.get("title", ""), f"{sctx}.title", required=True)
            note = self._lines(tbl.get("note"), f"{sctx}.note")
            rows: list[tuple[str, str, str]] = []
            consts = tbl.get("consts", [])
            for cctx, ctbl in self._items(
                consts, CONST_KEYS, f"{sctx}.consts", nonempty=True
            ):
                cname = self._ident(ctbl.get("name", ""), f"{cctx}.name")
                if not cname:
                    continue
                has_val, has_expr = "value" in ctbl, "expr" in ctbl
                if has_val == has_expr:
                    self._err(cctx, f"({cname}) set exactly one of value or expr")
                    continue
                cdesc = self._str(ctbl.get("desc", ""), f"{cctx}.desc")
                cfmt = self._format(ctbl, VALID_CONST_FORMATS, cctx)
                if has_val:
                    cval = ctbl["value"]
                    if not _is_int(cval) or not 0 <= cval <= 0xFFFF:
                        self._err(cctx, f"({cname}) invalid integer {cval!r}")
                        continue
                    rendered = _format_ca65_int(cval, cfmt)
                else:
                    rendered = self._str(
                        ctbl["expr"], f"{cctx}.expr", required=True
                    ).strip()
                    if not rendered:
                        continue
                    try:
                        _check_expr(rendered, self.symbols)
                    except ValueError as exc:
                        self._err(cctx, f"({cname}) {exc}")
                        continue
                self._add_sym(cname, cctx)
                rows.append((cname, rendered, cdesc))
            out.append(BlockSpec(title, note, tuple(rows)))
        return tuple(out)


def load_all_with_errors(
    regs_dir: Path = DEFAULT_REGS_DIR,
) -> tuple[RegDatabase, list[str]]:
    """Parse and validate all regs/*.toml files, returning (db, errors)."""
    errors: list[str] = []
    if not regs_dir.is_dir():
        return RegDatabase((), {}, {}, {}), [
            f"register directory not found: {regs_dir}"
        ]

    toml_files = sorted(p for p in regs_dir.glob("*.toml") if p.name != memmap.SOURCE)
    if not toml_files:
        errors.append(f"no .toml files found in {regs_dir}")

    modules: list[ModuleSpec] = []
    for path in toml_files:
        mod = _Parser(errors).parse_module(path)
        if mod is not None:
            modules.append(mod)

    by_name: dict[str, RegisterSpec] = {}
    by_bus_addr: dict[tuple[str, int], RegisterSpec] = {}
    modules_by_name: dict[str, ModuleSpec] = {}
    symbols_by_bus: dict[str, dict[str, str]] = {}

    for mod in modules:
        if mod.name in modules_by_name:
            errors.append(f"duplicate module {mod.name!r}")
        modules_by_name[mod.name] = mod

        bus_syms = symbols_by_bus.setdefault(mod.bus, {})
        for sym in mod.symbols:
            if sym in bus_syms:
                errors.append(
                    f"duplicate symbol {sym!r} on bus {mod.bus!r}: "
                    f"{bus_syms[sym]}.toml and {mod.name}.toml"
                )
            else:
                bus_syms[sym] = mod.name

        for reg in mod.regs:
            if reg.name in by_name:
                errors.append(f"duplicate register name {reg.name!r}")
            else:
                by_name[reg.name] = reg
            key = (reg.bus, reg.addr)
            if key in by_bus_addr:
                other = by_bus_addr[key]
                errors.append(
                    f"duplicate address ${reg.addr:04X} on bus {reg.bus!r}: "
                    f"{other.name} ({other.module}) and {reg.name} ({reg.module})"
                )
            else:
                by_bus_addr[key] = reg

    return RegDatabase(tuple(modules), by_name, by_bus_addr, modules_by_name), errors


def load_all(regs_dir: Path = DEFAULT_REGS_DIR) -> RegDatabase:
    """Load and validate regs/*.toml, raising ValueError on any schema error."""
    db, errors = load_all_with_errors(regs_dir)
    if errors:
        raise ValueError("invalid register definitions:\n  " + "\n  ".join(errors))
    return db


def _align_equates(rows: list[tuple[str, str, str]]) -> list[str]:
    if not rows:
        return []
    name_w = max(len(r[0]) for r in rows)
    val_w = max(len(r[1]) for r in rows)
    return [
        f"{n:<{name_w}} = {v:<{val_w}} ; {d}" if d else f"{n:<{name_w}} = {v}"
        for n, v, d in rows
    ]


def _field_rows(
    fields: tuple[FieldSpec, ...],
    presets: tuple[tuple[str, str, str], ...],
) -> list[tuple[str, str, str]]:
    rows: list[tuple[str, str, str]] = []
    for fld in fields:
        ffmt = fld.fmt or ("hex8" if fld.mask == 0xFF else "bin8")
        for vname, vval, vdesc in fld.values:
            rows.append((vname, _format_ca65_int(vval, ffmt), vdesc))
        if fld.name:
            rows.append((fld.name, _format_ca65_int(fld.mask, ffmt), fld.desc))
        if fld.mask_name:
            rows.append((fld.mask_name, _format_ca65_int(fld.mask, ffmt), fld.desc))
    rows.extend(presets)
    return rows


def _render_addr_file(
    source: str,
    comments: tuple[str, ...],
    regs: list[RegisterSpec],
) -> str:
    lines = [f"{GENERATED_PREFIX}{source} by tools/regs.py — do not edit."]
    lines.extend(f"; {line}" if line else ";" for line in comments)
    lines.append("")
    rows = [
        (r.name, f"${r.addr:04X}", r.desc) for r in sorted(regs, key=lambda r: r.addr)
    ]
    lines.extend(_align_equates(rows))
    return "\n".join(lines) + "\n"


def _append_block(lines: list[str], block: BlockSpec) -> None:
    if not block.rows:
        return
    lines.extend(["", f"; --- {block.title} ---"])
    lines.extend(f"; {line}" if line else ";" for line in block.note)
    lines.extend(_align_equates(list(block.rows)))


def render_ca65_inc(mod: ModuleSpec) -> str:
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
            lines, BlockSpec(f"{mod.name.upper()} write ports", (), port_rows)
        )

    for blk in mod.shared_fields.values():
        _append_block(lines, blk)
    for reg in mod.regs:
        rows = tuple(_field_rows(reg.fields, reg.presets))
        _append_block(lines, BlockSpec(f"{reg.name} (${reg.addr:04X})", reg.note, rows))
    for sec in mod.sections:
        _append_block(lines, sec)

    lines.extend(["", ".endif", ""])
    return "\n".join(lines)


def expected_outputs(
    db: RegDatabase, inc_dir: Path = DEFAULT_INC_DIR
) -> dict[Path, str]:
    """Return a map of generated output Path -> expected UTF-8 content."""
    outputs: dict[Path, str] = {}
    regs_inc_dir = inc_dir / "regs"
    asminc_note = (
        "Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.",
    )
    cpu_regs: list[RegisterSpec] = []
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
    db: RegDatabase, regs_dir: Path, inc_dir: Path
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
    regs_dir: Path = DEFAULT_REGS_DIR,
    inc_dir: Path = DEFAULT_INC_DIR,
) -> list[str]:
    """Validate regs/*.toml, and that generated files match disk."""
    db, errors = load_all_with_errors(regs_dir)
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
    regs_dir: Path = DEFAULT_REGS_DIR,
    inc_dir: Path = DEFAULT_INC_DIR,
) -> tuple[int, list[Path]]:
    """Validate regs/*.toml and write all generated files."""
    db = load_all(regs_dir)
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


def decode_value(
    db: RegDatabase,
    bus: str,
    addr: int,
    byte_val: int,
) -> str | None:
    """Decode an 8-bit value written to (bus, addr) into named bitmasks/enums."""
    if not 0 <= byte_val <= 0xFF:
        raise ValueError(f"byte value out of range: {byte_val!r}")
    reg = db.by_bus_addr.get((bus, addr))
    if reg is None:
        return None
    mod = db.modules_by_name[reg.module]
    fields = list(reg.fields)
    for key in reg.use_fields:
        fields.extend(mod.shared_fields[key].fields)
    if not fields:
        return None

    for fld in fields:
        if fld.mask == 0xFF:
            for vname, vval, _ in fld.values:
                if vval == byte_val:
                    return vname

    sub = sorted(
        (f for f in fields if f.mask != 0xFF), key=lambda f: f.mask, reverse=True
    )
    if not sub:
        return None

    parts: list[str] = []
    covered = 0
    for fld in sub:
        covered |= fld.mask
        part = byte_val & fld.mask
        if fld.values:
            matched = next((n for n, v, _ in fld.values if v == part), None)
            if matched is not None:
                parts.append(matched)
            elif part:
                parts.append(f"{fld.mask_name or f'mask${fld.mask:02X}'}=${part:02X}")
        elif fld.name:
            if part == fld.mask:
                parts.append(fld.name)
        elif fld.mask_name and part:
            parts.append(f"{fld.mask_name}=${part:02X}")

    leftover = byte_val & (~covered & 0xFF)
    if leftover:
        parts.append(f"unk=${leftover:02X}")
    return " | ".join(parts) if parts else "0"


def parse_reg_spec(db: RegDatabase, spec: str) -> tuple[int, str | None]:
    """Parse a register name or hex address (201D, $201D, 0x201D) into (addr, bus)."""
    text = spec.strip()
    reg = db.by_name.get(text.upper())
    if reg is not None:
        return reg.addr, reg.bus
    try:
        addr = int(text.removeprefix("$"), 16)
    except ValueError as exc:
        raise ValueError(f"unknown register name or hex address: {spec!r}") from exc
    if not 0 <= addr <= 0xFFFF:
        raise ValueError(f"register address out of range: {spec!r}")
    return addr, None


def resolve_reg(db: RegDatabase, spec: str, *, bus: str | None = None) -> RegisterSpec:
    """Resolve a register by symbol name or hex address ($201D / 0x201D)."""
    addr, named_bus = parse_reg_spec(db, spec)
    if named_bus is not None and bus is not None and named_bus != bus:
        reg = db.by_bus_addr[(named_bus, addr)]
        raise ValueError(f"register {reg.name} is on bus {named_bus!r}, not {bus!r}")
    eff_bus = named_bus or bus or "cpu"
    reg = db.by_bus_addr.get((eff_bus, addr))
    if reg is None:
        raise ValueError(f"no register defined at ${addr:04X} on bus {eff_bus!r}")
    return reg


def reg_groups(
    db: RegDatabase,
) -> dict[str, tuple[tuple[int, ...], tuple[int, ...], bool]]:
    """Build group -> (target_addrs, context_addrs, is_spu) map for consoles.py."""
    targets: dict[str, set[int]] = {}
    contexts: dict[str, set[int]] = {}
    buses: dict[str, set[str]] = {}
    for mod in db.modules:
        for reg in mod.regs:
            for grp in reg.groups:
                targets.setdefault(grp, set()).add(reg.addr)
                contexts.setdefault(grp, set()).add(reg.addr)
                buses.setdefault(grp, set()).add(reg.bus)
            for grp in reg.context_groups:
                contexts.setdefault(grp, set()).add(reg.addr)
                buses.setdefault(grp, set()).add(reg.bus)
    return {
        grp: (
            tuple(sorted(taddrs)),
            tuple(sorted(contexts[grp])),
            buses[grp] == {"spu"},
        )
        for grp, taddrs in sorted(targets.items())
    }


def _parse_byte(text: str) -> int:
    s = text.strip()
    if s.startswith("$"):
        val = int(s[1:], 16)
    elif s.startswith("%"):
        val = int(s[1:], 2)
    elif s.lower().startswith(("0x", "0b")):
        val = int(s, 0)
    else:
        val = int(s, 16)
    if not 0 <= val <= 0xFF:
        raise ValueError(f"byte value out of range: {text!r}")
    return val


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--regs-dir", type=Path, default=DEFAULT_REGS_DIR)
    parser.add_argument("--inc-dir", type=Path, default=DEFAULT_INC_DIR)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="Generate .inc files from regs/*.toml")
    sub.add_parser("check", help="Validate regs/*.toml and check freshness")
    p_dec = sub.add_parser("decode", help="Decode an 8-bit register value")
    p_dec.add_argument("reg", help="register name or hex address (VT_EXT_VID1, $201D)")
    p_dec.add_argument("value", help="8-bit value ($0F, 0x0F, %%00001111)")
    p_dec.add_argument("--bus", choices=sorted(VALID_BUSES), default=None)
    args = parser.parse_args(argv)

    try:
        if args.command == "generate":
            total, written = generate_outputs(args.regs_dir, args.inc_dir)
            print(f"OK: {total} generated files verified ({len(written)} updated)")
            return 0
        if args.command == "check":
            problems = check_outputs(args.regs_dir, args.inc_dir)
            if problems:
                for item in problems:
                    print(f"regs: {item}", file=sys.stderr)
                return 1
            db = load_all(args.regs_dir)
            print(
                f"OK: {len(db.modules)} register modules ({len(db.by_name)} registers) "
                "validated and up to date"
            )
            return 0
        db = load_all(args.regs_dir)
        reg = resolve_reg(db, args.reg, bus=args.bus)
        val = _parse_byte(args.value)
        decoded = decode_value(db, reg.bus, reg.addr, val)
        suffix = f" -> {decoded}" if decoded is not None else " (no bitfields defined)"
        print(f"{reg.name} (${reg.addr:04X}, {reg.bus}) = ${val:02X}{suffix}")
        return 0
    except ValueError as exc:
        print(f"regs: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
