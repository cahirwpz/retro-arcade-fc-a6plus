#!/bin/bash
# Helpers for the scripts in setup/install, which source this file. They run
# from the repository root, as setup/Makefile does.

set -eo pipefail

# Usage: logged NAME MESSAGE
# Print "setup: MESSAGE", then send the rest of the script's output to
# setup/build/NAME.log. If the script fails, show the log's last lines.
logged() {
  echo "setup: $2"
  mkdir -p setup/build
  log=setup/build/$1.log
  exec 3>&1 >"$log" 2>&1
  trap show_log_on_failure EXIT
}

show_log_on_failure() {
  local status=$?
  [ "$status" -eq 0 ] || tail -20 "$log" >&3
  exit "$status"
}

# Usage: fresh DIR...
# Empty each DIR, creating it if needed.
fresh() {
  rm -rf "$@"
  mkdir -p "$@"
}

# Usage: fetch URL OUTPUT [SHA256]
# Download URL to OUTPUT and, given SHA256, check the file against it.
fetch() {
  curl -fsSL -o "$2" "$1"
  if [ -n "${3:-}" ]; then
    echo "$3  $2" | sha256sum -c -
  fi
}
