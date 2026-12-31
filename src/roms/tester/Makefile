.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

include ../../mk/rom.mk

ROM     := $(BUILD)/tester.nes
CFG     := onebus.cfg
OBJDIR  := $(BUILD)/tester
SPUOBJS := $(OBJDIR)/spu_probe.o $(OBJDIR)/spu_math.o
TESTS   := test_mirrors test_cpu test_alu test_dma test_gfx test_spr test_audio test_spu test_spu_math test_pad
SRCS    := main steps $(TESTS)
OBJS    := $(patsubst %,$(OBJDIR)/%.o,$(SRCS))
LINK    := $(OBJDIR)/main.o $(LIB_OBJS) $(filter-out %/main.o,$(OBJS))

.PHONY: all verify
.SECONDARY: $(SPUOBJS)

all: $(ROM)

ifndef LIB_BUILT
.PHONY: build-lib
build-lib:
	$(MAKE) -C ../../lib

$(LIB_OBJS): build-lib
endif

$(OBJDIR):
	mkdir -p $@

# SPU programs, linked for shared RAM and embedded by their test.
$(OBJDIR)/spu_probe.bin: spu.cfg
$(OBJDIR)/spu_math.bin: spu_math.cfg

$(OBJDIR)/%.bin: $(OBJDIR)/%.o
	$(LD65) $(LD65FLAGS) -C $(filter %.cfg,$^) -o $@ -m $(@:.bin=.map) $<

$(OBJDIR)/test_spu.o: $(OBJDIR)/spu_probe.bin
$(OBJDIR)/test_spu_math.o: $(OBJDIR)/spu_math.bin
$(OBJDIR)/test_spu.o $(OBJDIR)/test_spu_math.o: EXTRA_CA65FLAGS := --bin-include-dir $(OBJDIR)

$(OBJDIR)/%.o: %.s | $(OBJDIR)
	$(ASSEMBLE_6502)

$(ROM): $(LINK) $(CFG)
	$(LD65) $(LD65FLAGS) -C $(CFG) -o $@ -m $(BUILD)/tester.map $(LINK)

verify: $(ROM)
	$(call VERIFY_INES,$(ROM),65552,4e45531a0400000b01000700000a0000)

-include $(OBJS:.o=.d) $(SPUOBJS:.o=.d)
