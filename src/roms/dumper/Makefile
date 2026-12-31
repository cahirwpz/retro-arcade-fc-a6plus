.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

include ../../mk/rom.mk

ROM    := $(BUILD)/dumper.nes
CFG    := mmc3.cfg
OBJDIR := $(BUILD)/dumper
SRCS   := main probe_mem sd_mmc sd_write i2c_probe ui
OBJS   := $(patsubst %,$(OBJDIR)/%.o,$(SRCS))
LINK   := $(OBJDIR)/main.o $(LIB_OBJS) $(patsubst %,$(OBJDIR)/%.o,probe_mem sd_mmc sd_write i2c_probe ui)

.PHONY: all verify

all: $(ROM)

ifndef LIB_BUILT
.PHONY: build-lib
build-lib:
	$(MAKE) -C ../../lib

$(LIB_OBJS): build-lib
endif

$(OBJDIR):
	mkdir -p $@

$(OBJDIR)/%.o: %.s | $(OBJDIR)
	$(ASSEMBLE_6502)

$(ROM): $(LINK) $(CFG)
	$(LD65) $(LD65FLAGS) -C $(CFG) -o $@ -m $(BUILD)/dumper.map $(LINK)

verify: $(ROM)
	$(call VERIFY_INES,$(ROM),65552,4e45531a020440000000000000000000)

-include $(OBJS:.o=.d)
