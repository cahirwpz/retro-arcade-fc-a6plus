# retro-arcade-fc-a6plus

Hardware notes, analysis tools and original homebrew for the Retro Arcade FC A6Plus.
Also sold as Powkiddy A6 Plus.

The goal is to turn a cheap VT369-based arcade console into a homebrew target.
Live probing of the 4 KiB internal ROM confirmed VT369 silicon.
See [hardware](docs/hardware.md) for what we know.

## What works and what is open

**Table 1.** Current reverse-engineering status (reference dump and one specimen)

| Area | Status | Confidence |
| --- | --- | --- |
| CPU & SoC | 6502-compatible VT369 (4 KiB on-die [boot](docs/boot.md#stage-0-on-die-boot-rom) + [SPU](docs/spu.md) ROM dumped) | Verified on hardware (R1, R3) |
| SPI NOR & boot | 8 MiB `W25Q64JV`; [cold boot](docs/boot.md), `0x100000` staging, `"GAMETABL"` | 8 MiB readback verified on hardware |
| TF card | FAT16/32 stock & `/GAMES` boot; SDHC read/write DMA (`$4330–$4347`) | Verified on hardware ([sd-card](docs/sd-card.md)) |
| Debug & recovery | TX-only [UART](docs/debug.md); [external 24C16 TF-slot boot or SPI flasher](docs/debug.md#de-bricking-spi-nor) | Disassembled; untested on board |
| LCD panel | `FT32QV02BT3C24`; ST7789 family 16-bit 8080 ([panel](docs/panel.md)) | Strong inference; tables matched |
| Disassembly & tools | 10 tracked `da65` maps (flash and SPU ROM) and `a6plus` CLI | Working via `source ./activate` |
| Live hardware | MMC3 `/GAMES` boot, mask ROM, 8 MiB flash and I²C `$E0` dumps | Verified, with custom SPU code; UART and panel ID open |

## Start here

- [Documentation guide](docs/README.md): board, SPU, LCD, boot, UART, flash and card.
- [Disassembly map](disasm/README.md): tracked `da65` segments, SPU ROM and register equates.
- [Tools](tools/README.md): inspect dumps, disassemble banks and inject test ROMs.
- [Homebrew](src/README.md): build the VT369 tester and mask-ROM / flash dumper.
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
With optional `wine`, `7zip` and `curl`, it also installs the `nintendulator` emulator.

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
