#!/bin/bash
# Usage: keys.sh
#
# Write the key files in setup/build/keys, but only when their content
# changed: venv holds the checkout path plus the hash of requirements.txt
# (Python venvs hardcode their absolute path), and NAME holds the hash of
# setup/install/NAME.sh, which pins its tool. Make compares mtimes, so a key
# file is newer than its target only when an input really changed. A
# checkout's fresh mtimes, or a CI cache restore at the same path, rebuild
# nothing.

set -e
mkdir -p setup/build/keys

put() {
  [ "$(cat "setup/build/keys/$1" 2>/dev/null)" = "$2" ] ||
    printf '%s\n' "$2" >"setup/build/keys/$1"
}

put venv "$(pwd) $(sha1sum requirements.txt)"
for script in setup/install/*.sh; do
  [ -e "$script" ] || continue
  name=${script##*/}
  put "${name%.sh}" "$(sha1sum "$script")"
done
