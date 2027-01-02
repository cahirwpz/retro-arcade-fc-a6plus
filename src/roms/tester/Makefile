.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

include ../../mk/rom.mk

# One ROM for each section of docs/todo.md; main.s holds their menus.
NAMES       := cpu video spu hw
cpu_TESTS   := test_mirrors test_cpu test_alu test_dma \
               test_banks test_dmalen test_dmadst test_irq test_freeze prng dma
video_TESTS := test_gfx test_spr test_bg test_flags test_sprdma scene dma
spu_TESTS   := test_audio test_spu test_spu_math
hw_TESTS    := test_pad

ROMS    := $(NAMES:%=$(BUILD)/%.nes)
CFG     := onebus.cfg
OBJDIR  := $(BUILD)/tester
SPUOBJS := $(OBJDIR)/spu_probe.o $(OBJDIR)/spu_math.o
MAINS   := $(NAMES:%=$(OBJDIR)/main_%.o)
TESTS   := $(foreach name,$(NAMES),$($(name)_TESTS))
OBJS    := $(MAINS) $(patsubst %,$(OBJDIR)/%.o,steps checks $(TESTS))

.PHONY: all verify
.SECONDARY: $(SPUOBJS)

all: $(ROMS)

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

$(MAINS): EXTRA_CA65FLAGS = -D ROM_$(@:$(OBJDIR)/main_%.o=%)
$(MAINS): main.s | $(OBJDIR)
	$(ASSEMBLE_6502)

VERIFY := $(NAMES:%=verify-%)
.PHONY: $(VERIFY)
verify: $(VERIFY)

$(VERIFY): verify-%: $(BUILD)/%.nes
	$(call VERIFY_INES,$<,65552,4e45531a0400000b01000700000a0000)

-include $(OBJS:.o=.d) $(SPUOBJS:.o=.d)

.SECONDEXPANSION:
$(ROMS): $(BUILD)/%.nes: $(OBJDIR)/main_%.o $(LIB_OBJS) $(OBJDIR)/steps.o $(OBJDIR)/checks.o \
		$$(addprefix $(OBJDIR)/,$$(addsuffix .o,$$($$*_TESTS))) $(CFG)
	$(LD65) $(LD65FLAGS) -C $(CFG) -o $@ -m $(@:.nes=.map) $(filter %.o,$^)
