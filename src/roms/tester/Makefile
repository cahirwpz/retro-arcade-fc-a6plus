.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

include ../../mk/rom.mk

ROM     := $(BUILD)/tester.nes
CFG     := onebus.cfg
SPU_CFG := spu.cfg
OBJDIR  := $(BUILD)/tester
SPU_BIN := $(OBJDIR)/spu_probe.bin
SRCS    := main test_mirrors test_cpu test_alu test_dma test_gfx test_spr test_audio test_spu
OBJS    := $(patsubst %,$(OBJDIR)/%.o,$(SRCS))
LINK    := $(OBJDIR)/main.o $(LIB_OBJS) $(patsubst %,$(OBJDIR)/%.o,test_mirrors test_cpu test_alu test_dma test_gfx test_spr test_audio test_spu)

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

$(OBJDIR)/spu_probe.o: spu_probe.s | $(OBJDIR)
	$(ASSEMBLE_6502)

$(SPU_BIN): $(OBJDIR)/spu_probe.o $(SPU_CFG)
	$(LD65) $(LD65FLAGS) -C $(SPU_CFG) -o $@ -m $(OBJDIR)/spu_probe.map $(OBJDIR)/spu_probe.o

$(OBJDIR)/test_spu.o: EXTRA_CA65FLAGS := --bin-include-dir $(OBJDIR)
$(OBJDIR)/test_spu.o: test_spu.s $(SPU_BIN) | $(OBJDIR)
	$(ASSEMBLE_6502)

$(OBJDIR)/%.o: %.s | $(OBJDIR)
	$(ASSEMBLE_6502)

$(ROM): $(LINK) $(CFG)
	$(LD65) $(LD65FLAGS) -C $(CFG) -o $@ -m $(BUILD)/tester.map $(LINK)

verify: $(ROM)
	$(call VERIFY_INES,$(ROM),65552,4e45531a0400000b01000700000a0000)

-include $(OBJS:.o=.d) $(OBJDIR)/spu_probe.d
