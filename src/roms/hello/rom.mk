HELLO_ROM  := $(BUILD)/hello.nes
HELLO_CFG  := src/roms/hello/mmc3.cfg
HELLO_OBJS := $(BUILD)/hello/hello.o

ROMS           += $(HELLO_ROM)
DEPS           += $(HELLO_OBJS:.o=.d)
VERIFY_TARGETS += verify-hello
SMOKE_ROMS     += $(HELLO_ROM)

.PHONY: hello verify-hello
hello: $(HELLO_ROM)

$(BUILD)/hello:
	mkdir -p $@

$(BUILD)/hello/%.o: src/roms/hello/%.s | $(BUILD)/hello
	$(ASSEMBLE_6502)

$(HELLO_ROM): $(HELLO_OBJS) $(HELLO_CFG)
	$(LD65) $(LD65FLAGS) -C $(HELLO_CFG) -o $@ -m $(BUILD)/hello.map $(HELLO_OBJS)

verify-hello: $(HELLO_ROM)
	$(call VERIFY_INES,$(HELLO_ROM),65552,4e45531a020440000000000000000000)
