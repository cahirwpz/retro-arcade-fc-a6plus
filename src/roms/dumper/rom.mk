DUMPER_ROM  := $(BUILD)/dumper.nes
DUMPER_CFG  := src/roms/dumper/mmc3.cfg
DUMPER_SRCS := main console probe_mem sd_mmc sd_write i2c_probe ui
DUMPER_OBJS := $(patsubst %,$(BUILD)/dumper/%.o,$(DUMPER_SRCS))
DUMPER_CARD := $(BUILD)/dumper-card.img

ROMS           += $(DUMPER_ROM)
DEPS           += $(DUMPER_OBJS:.o=.d)
VERIFY_TARGETS += verify-dumper
SMOKE_ROMS     += $(DUMPER_ROM)
TEST_DIRS      += src/roms/dumper

.PHONY: dumper verify-dumper dumper-card
dumper: $(DUMPER_ROM)
dumper-card: $(DUMPER_CARD)

$(BUILD)/dumper:
	mkdir -p $@

$(BUILD)/dumper/%.o: src/roms/dumper/%.s | $(BUILD)/dumper
	$(ASSEMBLE_6502)

$(DUMPER_ROM): $(DUMPER_OBJS) $(DUMPER_CFG)
	$(LD65) $(LD65FLAGS) -C $(DUMPER_CFG) -o $@ -m $(BUILD)/dumper.map $(DUMPER_OBJS)

$(DUMPER_CARD): $(DUMPER_ROM) src/roms/dumper/mkcard.py tools/fat.py
	$(PYTHON) src/roms/dumper/mkcard.py --rom $(DUMPER_ROM) --output $@ --force

verify-dumper: $(DUMPER_ROM)
	$(call VERIFY_INES,$(DUMPER_ROM),65552,4e45531a020440000000000000000000)
