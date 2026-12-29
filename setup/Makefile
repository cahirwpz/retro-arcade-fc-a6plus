# Sets up the environment: the venv, pinned cc65, and the a6plus launcher.
# activate runs it from the repo root:
#
#   make -s -j"$(nproc)" -f setup/Makefile
#
# The tools go to .venv; its own state (key files, unpacked sources, logs)
# goes to setup/build. build/ is left to ROM builds.
#
# Targets depend on key files in setup/build/keys/, not on sources; see
# setup/keys.sh. So a set-up checkout costs one call of keys.sh, and a CI
# cache restore builds nothing.

.DELETE_ON_ERROR:

REMOVE = if [ -e $(1) ]; then printf '  %-14s %s\n' '[rm]' '$(1)'; rm -rf $(1); fi

BIN := .venv/bin
KEYS := setup/build/keys

# Not for clean, which would otherwise leave fresh keys behind.
ifneq ($(MAKECMDGOALS),clean)
$(shell setup/keys.sh)
endif

.PHONY: all clean

all: setup/build/packages.ok .venv/.installed $(BIN)/a6plus $(BIN)/ca65

# Removes the tools and this file's state; the next activate starts afresh.
# The pre-commit hook stays, and fails until then.
clean:
	$(call REMOVE,.venv)
	$(call REMOVE,setup/build)

# CI runs the hooks directly; a git hook there would be pointless.
ifneq ($(GITHUB_ACTIONS),true)
all: hooks
.PHONY: hooks
hooks: | .venv/.installed setup/build/packages.ok
	@[ -e "$$(git rev-parse --git-path hooks/pre-commit)" ] || \
	$(BIN)/pre-commit install
endif

# Checked once per check-packages.sh change; CI caches the mark.
setup/build/packages.ok: setup/check-packages.sh
	@setup/check-packages.sh
	@touch $@

.venv/.installed: $(KEYS)/venv | setup/build/packages.ok
	@python3 -m venv .venv
	@$(BIN)/python3 -m pip -q install -U -r requirements.txt
	@touch $@

# ca65 stands for the five tools copied. + passes make's jobserver on to the
# cc65 build.
$(BIN)/ca65: $(KEYS)/cc65 | .venv/.installed setup/build/packages.ok
	+@setup/install/cc65.sh

# Relocatable launcher for tools/a6plus.py on PATH via .venv/bin.
$(BIN)/a6plus: | .venv/.installed
	@printf '%s\n' '#!/bin/sh' \
	  'dir=$$(CDPATH="" cd -- "$$(dirname -- "$$0")" && pwd)' \
	  'exec "$${dir}/python3" "$${dir}/../../tools/a6plus.py" "$$@"' > $@
	@chmod +x $@
