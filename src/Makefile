.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

ROMS := dumper tester

.PHONY: all lib $(ROMS) verify

all: $(ROMS)

lib:
	$(MAKE) -C lib

$(ROMS): lib
	$(MAKE) -C roms/$@ LIB_BUILT=1

verify: $(ROMS)
	@for rom in $(ROMS); do \
		$(MAKE) -C roms/$$rom verify LIB_BUILT=1 || exit 1; \
	done
