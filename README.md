# vt369-homebrew

Building an open, hardware-verified VT369 programmer's reference, 6502 toolchain and multi-board RE tools.
Familiarity with 6502 assembly and NES hardware ([NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki)) is assumed.

## Why VT369?

Inside many budget handhelds sits a VT369 chip built on a familiar NES core.
Beyond standard NES hardware, the silicon adds concrete upgrades:

- **Faster CPU & math:** 3× 6502 speed (`CPU5M`) plus a memory-mapped 16×16 multiplier and 32÷16 divider.
- **RAM & banking:** 4 KiB RAM, 8 KiB `$6000` WRAM and MMC3/OneBus banking to 32 MiB.
- **Faster VRAM access:** CPU-mapped nametables (`$3000`) and palettes (`$5000`), plus bulk VRAM/OAM DMA.
- **Extended video:** chunky 4bpp/8bpp tiles, 128 sprites and 256 BG + 256 sprite RGB555 colours.
- **Sound CPU (SPU):** second 6502-like core, 6 KiB private RAM, ADPCM decoder and stereo DACs.
- **On-chip I/O:** SDHC sector DMA, SPI flash, debug UART and `/GAMES` boot on TF boards.

## What this repo offers—and what is still open

VRT published no VT369 datasheet, and real silicon already contradicts MAME and NintendulatorNRS.
We reverse-engineer firmware and probe live hardware to build an evidence-backed reference and toolkit:

- **Ready to reuse:** complete NES/VT369 `ca65` headers, ROM templates, test ROMs and multi-board RE tools.
- **Verified on one A6Plus unit:** `/GAMES` boot, 3× speed, custom SPU code, SDHC DMA and dumps.
- **Disassembled, untested on silicon:** extended video, bulk DMA, mul/div math, stock SPU ROM and 24C16 recovery.
- **Honest scope:** bare-metal 6502 assembly (`ca65`/`ld65`), not a C game SDK; open items live in [docs/todo.md](docs/todo.md).

## Supported boards

Reusable VT369 SoC docs live in `docs/`; board-specific notes live under `docs/boards/`.
Only 2 of 100 audited consoles have a TF slot; the rest need a SPI flasher.

**Table 1.** Board profiles and console registry status

| Target | Flash & deploy | Docs & maps | Status |
| --- | --- | --- | --- |
| `a6plus` (A6Plus) | 8 MiB SPI + TF `/GAMES` | [docs](docs/boards/a6plus/hardware.md), [maps](disasm/README.md) | Verified on one specimen |
| `gb50_150` (GB-50) | 16 MiB QSPI + TF `/GAMES` | [docs](docs/boards/gb50_150/hardware.md), [maps](disasm/README.md) | Reference dump only |
| Other VT369/VT36x | SPI or parallel flash | [consoles.json](docs/consoles.json) | 100 MAME sets audited |

## Start here

New to this repository? Pick your starting track:

- **Build homebrew:** install the toolchain ([Host setup](setup/README.md)), then read [docs](docs/README.md) and [ROM templates](src/README.md).
- **Reverse-engineer a board:** explore the [console registry](docs/consoles.json), [disassembly maps](disasm/README.md) and [host tools](tools/README.md).
- **Help prove real silicon:** run our test ROM ([src](src/README.md)) or pick an open probe in [todo](docs/todo.md).
- **Repository rules:** see [Working rules](AGENTS.md) for evidence labels and contribution boundaries.

## Scope

We publish only clean-room documentation, tools and homebrew source; see [LICENSE](LICENSE).
No stock firmware, commercial ROMs, extracted assets or PCB schematics belong in Git.
No affiliation with any retailer or chip vendor is implied.
