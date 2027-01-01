.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

PYTHON ?= python3
MAME ?= mame
BOARD ?= a6plus
BUILD := build
DOCS := README.md AGENTS.md docs disasm .agents tools src setup/README.md checks
TEST_DIRS := checks tools
# MAME's nes driver has no mapper 256, so it cannot load tester.nes.
SMOKE_ROMS := $(BUILD)/dumper.nes
CARD_IMG := $(BUILD)/card.img

.PHONY: all dumper tester hwref card verify-rom smoke-nes test docs-check check clean

all:
	$(MAKE) -C src BOARD=$(BOARD)

dumper tester:
	$(MAKE) -C src $@ BOARD=$(BOARD)

hwref:
	$(PYTHON) tools/hwref.py generate

card: all
	$(PYTHON) tools/mkcard.py --dumper-slots \
		--rom DMP:$(BUILD)/dumper.nes \
		--rom TST:$(BUILD)/tester.nes \
		--output $(CARD_IMG) --force

verify-rom: all
	$(MAKE) -C src verify BOARD=$(BOARD)

smoke-nes: all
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
	$(PYTHON) checks/regnames.py $(DOCS)
	$(PYTHON) checks/evidence.py
	$(PYTHON) checks/pins.py
	$(PYTHON) tools/consoles.py validate
	$(PYTHON) tools/hwref.py check

check: docs-check test verify-rom

clean:
	rm -rf $(BUILD)
