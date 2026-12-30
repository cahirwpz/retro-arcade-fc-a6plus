# retro-arcade-fc-a6plus

Hardware notes, analysis tools and original homebrew for the Retro Arcade FC A6Plus.
Also sold as Powkiddy A6 Plus.

The goal is to turn a cheap VT36x-based arcade console into a homebrew target.
The SoC model is a strong inference, not a physical chip identification.
See [hardware](docs/hardware.md) for what we know.

## What works and what is open

**Table 1.** Current reverse-engineering status (reference dump and one specimen)

| Area | Status | Confidence |
| --- | --- | --- |
| CPU & SoC | 6502-compatible VT369 (4 KiB `$1000` ROM confirmed) | Observed on hardware (R1, R3) |
| SPI NOR & boot | 8 MiB `W25Q64JV`; [cold boot](docs/boot.md), `0x100000` staging, `"GAMETABL"` cache | Observed in reference dump |
| TF card | FAT16/32; `/SYS/POTS.DLL` stock trigger, `/GAMES` LFN browser | Observed in reference dump |
| Debug & recovery | TX-only [UART](docs/debug.md) (`$4198–$419D`); external 3.3 V SPI recovery | Inferred; untested on board |
| LCD panel | `FT32QV02BT3C24`; ST7789 family 16-bit 8080 ([panel](docs/panel.md)) | Strong inference; ID unread |
| Disassembly & tools | 9 tracked `da65` maps and `a6plus` CLI | Working via `source ./activate` |
| Live hardware | MMC3 `/GAMES` boot, NOR XIP, `$1000` ROM and SD DMA reads | Verified; UART and panel ID open |

## Start here

- [Documentation guide](docs/README.md): board, LCD, boot, UART, flash and card.
- [Disassembly map](disasm/README.md): tracked `da65` segments and register equates.
- [Tools](tools/README.md): inspect dumps, disassemble banks and inject test ROMs.
- [Homebrew](src/README.md): build the first MMC3 test.
- [Working rules](AGENTS.md): evidence, scope and checks.

## Quick start

On Debian or Ubuntu, install the host prerequisites:

```sh
sudo apt install git git-lfs python3 python3-venv make gcc
git lfs install
source ./activate
make check
```

`source ./activate` creates `.venv`, builds pinned `cc65`, installs Git
hooks and puts `a6plus` on `PATH`.
The ROMs build under `build/`. Custom MMC3 `/GAMES` boot is verified on hardware.

The CLI also works without the virtual environment via `python3 tools/a6plus.py`.

```sh
a6plus flash private/flash.u3
a6plus lcd private/flash.u3
a6plus disasm private/flash.u3 --all --output-dir build/disasm
a6plus card private/card.img
```

## Scope

We keep original documentation, tools and homebrew source. We do not
distribute stock firmware, ROMs, extracted files or PCB design material.
See [LICENSE](LICENSE).

No affiliation with or endorsement by any retailer or chip vendor is implied.
