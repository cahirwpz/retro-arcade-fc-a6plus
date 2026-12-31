.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

PYTHON ?= python3
MAME ?= mame
BUILD := build
DOCS := README.md AGENTS.md docs disasm .agents tools src checks
TEST_DIRS := checks tools

include src/mk/rom.mk
include src/roms/hello/rom.mk
include src/roms/dumper/rom.mk

.PHONY: all check test docs-check verify-rom smoke-nes clean

all: $(ROMS)

verify-rom: $(VERIFY_TARGETS)

smoke-nes: $(SMOKE_ROMS)
	@PATH="$$PATH:/usr/games"; \
	if ! command -v $(MAME) >/dev/null 2>&1; then \
		echo "smoke-nes: $(MAME) not found (optional: sudo apt install mame)"; \
		exit 0; \
	fi; \
	mkdir -p $(BUILD)/snap; \
	for rom in $(SMOKE_ROMS); do \
		name=$$(basename "$$rom" .nes); \
		rm -rf "$(BUILD)/snap/nes"; \
		$(MAME) nes -cart "$$(pwd)/$$rom" -video none -sound none \
			-seconds_to_run 3 -snapshot_directory "$$(pwd)/$(BUILD)/snap" \
			-state_directory "$$(pwd)/$(BUILD)/snap" \
			-snapname "$$name" -snapsize 256x240 -autosave || exit 1; \
		rm -rf "$(BUILD)/snap/nes"; \
	done

test:
	@for dir in $(TEST_DIRS); do \
		$(PYTHON) -m unittest discover -s "$$dir" -p '*_tests.py' || exit 1; \
	done

docs-check:
	$(PYTHON) checks/cogload.py $(DOCS)
	$(PYTHON) checks/links.py $(DOCS)
	$(PYTHON) checks/pins.py

check: docs-check test verify-rom

clean:
	rm -rf $(BUILD)

-include $(DEPS)
