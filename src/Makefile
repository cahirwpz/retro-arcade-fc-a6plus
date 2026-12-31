.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

BOARD ?= a6plus
ROMS := dumper tester

.PHONY: all lib $(ROMS) verify

all: $(ROMS)

lib:
	$(MAKE) -C lib

$(ROMS): lib
	$(MAKE) -C roms/$@ LIB_BUILT=1 BOARD=$(BOARD)

verify: $(ROMS)
	@for rom in $(ROMS); do \
		$(MAKE) -C roms/$$rom verify LIB_BUILT=1 BOARD=$(BOARD) || exit 1; \
	done
