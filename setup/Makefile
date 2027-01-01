# Sets up the environment: the venv, pinned cc65, the vt369 launcher and the
# optional NintendulatorNRS emulator.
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

all: setup/build/packages.ok .venv/.installed .venv/.tools-path $(BIN)/vt369 $(BIN)/ca65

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
	@hook="$$(git rev-parse --git-path hooks/pre-commit)"; \
	grep -Fq "INSTALL_PYTHON=$$(pwd)/$(BIN)/python3" "$$hook" 2>/dev/null || \
	$(BIN)/pre-commit install

# The optional emulator, with a report instead of a failure; the next run
# tries again. CI has no use for it.
all: optional
.PHONY: optional
optional: | .venv/.installed
	@missing=; \
	for need in wine:wine 7z:7zip curl:curl; do \
	  command -v "$${need%%:*}" >/dev/null || missing="$$missing $${need#*:}"; \
	done; \
	if [ -n "$$missing" ]; then \
	  echo "setup: optional packages missing:$$missing (for nintendulator)"; \
	  echo "  Run: sudo apt-get install$$missing"; \
	fi
	@$(MAKE) -s -f setup/Makefile $(BIN)/nintendulator || \
	echo "setup: NintendulatorNRS not installed; see setup/build/nintendulator.log"
endif

# Checked once per check-packages.sh change; CI caches the mark.
setup/build/packages.ok: setup/check-packages.sh
	@setup/check-packages.sh
	@touch $@

# --force-reinstall rewrites script shebangs if the checkout path changed,
# while leaving cc65 and nintendulator inside .venv intact.
.venv/.installed: $(KEYS)/venv | setup/build/packages.ok
	@python3 -m venv .venv
	@$(BIN)/python3 -m pip -q install -U --force-reinstall -r requirements.txt
	@touch $@

# Lets checks/ import tools/vt369lib. The path is relative to site-packages, so
# the checkout can move; a new Python version brings a new site-packages.
.venv/.tools-path: .venv/.installed
	@site=$$($(BIN)/python3 -c 'import sysconfig; print(sysconfig.get_path("purelib"))') && \
	echo ../../../../tools > "$$site/vt369lib.pth"
	@touch $@

# ca65 stands for the five tools copied. + passes make's jobserver on to the
# cc65 build.
$(BIN)/ca65: $(KEYS)/cc65 | .venv/.installed setup/build/packages.ok
	+@setup/install/cc65.sh

# The key holds the install script's hash. Wrappers in setup/bin go to
# .venv/bin; changing one copies it again without installing its tool afresh.
.venv/nintendulator/Nintendulator.exe: $(KEYS)/nintendulator | .venv/.installed
	@setup/install/nintendulator.sh

WRAPPERS := $(addprefix $(BIN)/,nintendulator wine-app)
$(WRAPPERS): $(BIN)/%: setup/bin/%
	@cp $< $@

$(BIN)/nintendulator: .venv/nintendulator/Nintendulator.exe | $(BIN)/wine-app
$(BIN)/wine-app: | .venv/.installed

# Relocatable launcher for tools/vt369.py on PATH via .venv/bin.
$(BIN)/vt369: | .venv/.installed
	@rm -f $(BIN)/a6plus
	@printf '%s\n' '#!/bin/sh' \
	  'dir=$$(CDPATH="" cd -- "$$(dirname -- "$$0")" && pwd)' \
	  'exec "$${dir}/python3" "$${dir}/../../tools/vt369.py" "$$@"' > $@
	@chmod +x $@
