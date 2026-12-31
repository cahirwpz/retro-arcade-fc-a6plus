# Shared 6502 / VT369 ROM build settings and recipes.

CA65 ?= ca65
LD65 ?= ld65
CA65FLAGS := --cpu 6502 --warnings-as-errors -I src/inc
LD65FLAGS := --warnings-as-errors

ROMS :=
DEPS :=
VERIFY_TARGETS :=
SMOKE_ROMS :=

# Assemble $< -> $@ and emit automatic .include/.incbin depfile alongside $@.
define ASSEMBLE_6502
	$(CA65) $(CA65FLAGS) --create-dep $(@:.o=.d) -o $@ $<
endef

# Verify an iNES ROM against a6plus plus explicit byte length and 16-byte header.
# Usage: $(call VERIFY_INES,<rom>,<bytes>,<header_hex>)
define VERIFY_INES
	$(PYTHON) tools/a6plus.py rom $(1)
	$(PYTHON) -c 'from pathlib import Path; b=Path("$(1)").read_bytes(); assert len(b)==$(2) and b[:16].hex()=="$(3)", f"bad ROM: {len(b)} {b[:16].hex()}"'
endef
