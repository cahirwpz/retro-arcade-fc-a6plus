#!/usr/bin/env python3
"""Validate regs/*.toml, generate ca65/da65 .inc headers, and decode register values.

Subcommands:
  generate  Render src/inc/regs/*.inc, src/inc/regs/cpu_all.inc, and src/inc/*.inc
            from regs/*.toml, and the memory map from regs/memory.toml.
  check     Validate regs/*.toml and verify all generated .inc files are up to date.
  decode    Decode an 8-bit register value using bitmasks from regs/*.toml.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from vt369lib import regdb, reggen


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
    parser.add_argument("--regs-dir", type=Path, default=regdb.DEFAULT_REGS_DIR)
    parser.add_argument("--inc-dir", type=Path, default=reggen.DEFAULT_INC_DIR)
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("generate", help="Generate .inc files from regs/*.toml")
    sub.add_parser("check", help="Validate regs/*.toml and check freshness")
    p_dec = sub.add_parser("decode", help="Decode an 8-bit register value")
    p_dec.add_argument("reg", help="register name or hex address (VT_EXT_VID1, $201D)")
    p_dec.add_argument("value", help="8-bit value ($0F, 0x0F, %%00001111)")
    p_dec.add_argument("--bus", choices=sorted(regdb.VALID_BUSES), default=None)
    args = parser.parse_args(argv)

    try:
        if args.command == "generate":
            total, written = reggen.generate_outputs(args.regs_dir, args.inc_dir)
            print(f"OK: {total} generated files verified ({len(written)} updated)")
            return 0
        if args.command == "check":
            problems = reggen.check_outputs(args.regs_dir, args.inc_dir)
            if problems:
                for item in problems:
                    print(f"regs: {item}", file=sys.stderr)
                return 1
            db = regdb.load_all(args.regs_dir)
            print(
                f"OK: {len(db.modules)} register modules ({len(db.by_name)} registers) "
                "validated and up to date"
            )
            return 0
        db = regdb.load_all(args.regs_dir)
        reg = regdb.resolve_reg(db, args.reg, bus=args.bus)
        val = _parse_byte(args.value)
        decoded = regdb.decode_value(db, reg.bus, reg.addr, val)
        suffix = f" -> {decoded}" if decoded is not None else " (no bitfields defined)"
        print(f"{reg.name} (${reg.addr:04X}, {reg.bus}) = ${val:02X}{suffix}")
        return 0
    except ValueError as exc:
        print(f"regs: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
