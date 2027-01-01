---
name: compare-roms
description: >-
  Check that a changed VT369 ROM still behaves like the old one by playing the
  same keys on both in NintendulatorNRS. Use after refactoring ROM code.
---

# Compare two ROMs in the emulator

Save the old ROM outside `build/` before editing.
Read the key sequence from the ROM's menu code; do not store it here.

## Run one ROM

This needs `Xwayland`, `xdotool` and ImageMagick besides [NintendulatorNRS](../../../setup/README.md).
Run it from the repo root in `bash`, with `rom` set to an absolute path:

```sh
tmp=$(mktemp -d -p "$PWD/build")
cp -a .venv/wine "$tmp/wine"
exec 3< <(exec Xwayland -displayfd 1 -geometry 1000x900 -noreset); xserver=$!
read -r display <&3    # returns once the server is ready
export DISPLAY=:$display WINEPREFIX="$tmp/wine" WINEDEBUG=-all
unset WAYLAND_DISPLAY
nrs='HKCU\SOFTWARE\Nintendulator'
wine reg add "$nrs" /v SizeMult /t REG_DWORD /d 2 /f
wine reg add "$nrs" /v PosX /t REG_DWORD /d 0 /f
wine reg add "$nrs" /v PosY /t REG_DWORD /d 0 /f
wine reg add "$nrs" /v ButtonsStdController1 /t REG_BINARY /f /d \
  2d0000002c0000002e0000002f00000017000000250000002400000026000000"$(printf %016d 0)"
(cd .venv/nintendulator && exec wine Nintendulator.exe "$(winepath -w "$rom")") &
win=$(xdotool search --sync --onlyvisible --name 'NintendulatorNRS - ' | head -1)
sleep 2
xdotool windowfocus "$win"
xdotool keydown x; sleep 0.1; xdotool keyup x; sleep 0.5
import -window "$win" "$tmp/1.png"
wineserver -k; kill $xserver
```

- **Keys:** `x z c v i k j l` press A, B, SELECT, START, up, down, left and right.
  The registry value holds their DirectInput scan codes, four bytes each.
- **Isolation:** the emulator reads keys only while focused, so use the private display.
  Never send keys to the user's desktop or change their `.venv/wine`.
- **Window:** `PosX` and `PosY` replace the saved desktop position, which misplaces the window here.
- **Cleanup:** delete `$tmp` afterwards, since each prefix takes 1.7 GB.
- **Parallel runs:** each run gets its own display and Wine prefix.

## Compare

1. Play the same keys on both ROMs and take a screenshot after each step.
2. Check that the screens change between steps. If no key arrives, both ROMs still match.
3. Count differing pixels with `compare -metric AE old.png new.png null:`.
4. Look at every difference. Live counters, such as SPU timers, always differ.
5. Repeat after pressing `START` or running other tests first, to expose leftover state.

Screenshots do not cover sound.
A match only means "same as before in this emulator"; `observed` needs a [console run](../../../docs/references.md#evidence).
