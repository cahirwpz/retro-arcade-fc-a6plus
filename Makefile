.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

PYTHON ?= python3
CA65 ?= ca65
LD65 ?= ld65
BUILD := build
ROM := $(BUILD)/hello.nes
DOCS := README.md AGENTS.md docs disasm .agents tools src checks

.PHONY: all check test docs-check verify-rom clean
all: $(ROM)

$(BUILD):
	mkdir -p $@

$(BUILD)/hello.o: src/hello/hello.s | $(BUILD)
	$(CA65) --cpu 6502 --warnings-as-errors -o $@ $<

$(ROM): $(BUILD)/hello.o src/hello/mmc3.cfg
	$(LD65) --warnings-as-errors -C src/hello/mmc3.cfg -o $@ -m $(BUILD)/hello.map $<

verify-rom: $(ROM)
	$(PYTHON) tools/a6plus.py rom $(ROM)
	$(PYTHON) -c 'from pathlib import Path; p=Path("$(ROM)").read_bytes(); assert len(p)==65552 and p[:16].hex()=="4e45531a020440000000000000000000"'

test:
	$(PYTHON) -m unittest discover -s checks -p '*_tests.py'
	$(PYTHON) -m unittest discover -s tools -p '*_tests.py'

docs-check:
	$(PYTHON) checks/cogload.py $(DOCS)
	$(PYTHON) checks/links.py $(DOCS)
	$(PYTHON) checks/pins.py

check: docs-check test verify-rom

clean:
	rm -rf $(BUILD)
