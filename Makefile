.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

PYTHON ?= python3
CA65 ?= ca65
LD65 ?= ld65
MAME ?= mame
BUILD := build
ROM := $(BUILD)/hello.nes
DUMPER_ROM := $(BUILD)/dumper.nes
DUMPER_CARD := $(BUILD)/dumper-card.img
DUMPER_SRCS := main console probe_mem sd_mmc sd_write i2c_probe ui
DUMPER_OBJS := $(patsubst %,$(BUILD)/dumper/%.o,$(DUMPER_SRCS))
DOCS := README.md AGENTS.md docs disasm .agents tools src checks

.PHONY: all check test docs-check verify-rom dumper-card smoke-nes clean
all: $(ROM) $(DUMPER_ROM)

$(BUILD) $(BUILD)/dumper:
	mkdir -p $@

$(BUILD)/hello.o: src/hello/hello.s | $(BUILD)
	$(CA65) --cpu 6502 --warnings-as-errors -o $@ $<

$(ROM): $(BUILD)/hello.o src/hello/mmc3.cfg
	$(LD65) --warnings-as-errors -C src/hello/mmc3.cfg -o $@ -m $(BUILD)/hello.map $<

$(BUILD)/dumper/main.o: src/dumper/assets/base7mono8x8.chr

$(BUILD)/dumper/%.o: src/dumper/%.s src/dumper/dumper.inc disasm/hw.inc | $(BUILD)/dumper
	$(CA65) --cpu 6502 --warnings-as-errors -o $@ $<

$(DUMPER_ROM): $(DUMPER_OBJS) src/dumper/mmc3.cfg
	$(LD65) --warnings-as-errors -C src/dumper/mmc3.cfg -o $@ -m $(BUILD)/dumper.map $(DUMPER_OBJS)

dumper-card: $(DUMPER_ROM)
	$(PYTHON) src/dumper/mkcard.py --rom $(DUMPER_ROM) --output $(DUMPER_CARD) --force

smoke-nes: $(ROM) $(DUMPER_ROM)
	@PATH="$$PATH:/usr/games"; \
	if ! command -v $(MAME) >/dev/null 2>&1; then \
		echo "smoke-nes: $(MAME) not found (optional: sudo apt install mame)"; \
		exit 0; \
	fi; \
	mkdir -p $(BUILD)/snap; \
	for rom in $(ROM) $(DUMPER_ROM); do \
		name=$$(basename "$$rom" .nes); \
		rm -rf "$(BUILD)/snap/nes"; \
		$(MAME) nes -cart "$$(pwd)/$$rom" -video none -sound none \
			-seconds_to_run 3 -snapshot_directory "$$(pwd)/$(BUILD)/snap" \
			-state_directory "$$(pwd)/$(BUILD)/snap" \
			-snapname "$$name" -snapsize 256x240 -autosave || exit 1; \
		rm -rf "$(BUILD)/snap/nes"; \
	done

verify-rom: $(ROM) $(DUMPER_ROM)
	$(PYTHON) tools/a6plus.py rom $(ROM)
	$(PYTHON) tools/a6plus.py rom $(DUMPER_ROM)
	$(PYTHON) -c 'from pathlib import Path; hdr="4e45531a020440000000000000000000"; assert all(len(b)==65552 and b[:16].hex()==hdr for b in (Path("$(ROM)").read_bytes(), Path("$(DUMPER_ROM)").read_bytes()))'

test:
	$(PYTHON) -m unittest discover -s checks -p '*_tests.py'
	$(PYTHON) -m unittest discover -s tools -p '*_tests.py'
	$(PYTHON) -m unittest discover -s src/dumper -p '*_tests.py'

docs-check:
	$(PYTHON) checks/cogload.py $(DOCS)
	$(PYTHON) checks/links.py $(DOCS)
	$(PYTHON) checks/pins.py

check: docs-check test verify-rom

clean:
	rm -rf $(BUILD)
