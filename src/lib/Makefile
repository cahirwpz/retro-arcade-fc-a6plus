.DEFAULT_GOAL := all
.DELETE_ON_ERROR:

include ../mk/rom.mk

OBJDIR := $(BUILD)/lib
OBJS   := $(OBJDIR)/console.o

.PHONY: all

all: $(OBJS)

$(OBJDIR):
	mkdir -p $@

$(OBJDIR)/%.o: %.s | $(OBJDIR)
	$(ASSEMBLE_6502)

-include $(OBJS:.o=.d)
