# retro-arcade-fc-a6plus

Homebrew documentation, tools and original 6502 ROMs for cheap VT369 consoles.
First supported board: Retro Arcade FC A6Plus (also sold as Powkiddy A6 Plus).

## Why VT369?

Inside a budget handheld sits a 6502-compatible SoC built on a familiar NES/MMC3 core.
If you know 6502 and NES architecture ([NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki)), you get major upgrades:

- **3× 6502 (`CPU5M`):** 4 KiB RAM, 8 KiB WRAM, direct VRAM/CGRAM, bulk DMA and mul/div ALU.
- **Extended video:** packed 4bpp/8bpp tiles, 512-colour RGB555 palettes and 128 sprites.
- **Second 6502-like SPU:** 6 KiB private RAM, hardware ADPCM/synth decoder, channel summer and stereo DACs.
- **Zero-mod deployment:** boot `/GAMES/*.NES` from FAT16/32 TF cards, with raw SDHC DMA and TX UART.

Reusable VT369 SoC docs live separately from board-specific notes, ready for future VT369/VT36x PCBs.

## Real silicon status

Live VT369 silicon already diverges from MAME and NintendulatorNRS on SPU timing, opcodes and audio blocks.

**Table 1.** Verified silicon capabilities and open hardware work (A6Plus specimen)

| Area | Status | Evidence |
| --- | --- | --- |
| Main CPU & banking | VT369 confirmed (4 KiB ROM dumped); 3× [CPU5M](docs/cpu.md); MMC3 `/GAMES` boot | Verified on hardware |
| Video & VRAM | Direct `$3000`/`$5000` mirrors, [bulk DMA](docs/vram.md) and [extended video](docs/video.md) | Disassembled; live test open |
| Sound CPU ([SPU](docs/spu.md)) | Custom SPU code, 6 KiB RAM, `BRA`, summer and 10.74 MHz timer | Verified on hardware |
| Storage ([SD](docs/sd-card.md) / flash) | FAT16/32 `/GAMES` boot; SDHC read/write DMA; 8 MiB `W25Q64JV` readback | Verified on hardware |
| Board & recovery | ST7789 [panel](docs/panel.md) tables; TX [UART](docs/uart.md); 24C16/SPI [recovery](docs/recovery.md) | Disassembled; probing open |
| Toolchain & maps | `ca65`/`ld65` ROMs, `a6plus` CLI and 10 tracked `da65` maps | Working via `source ./activate` |

## Start here

- **Homebrew authors:** [Documentation guide](docs/README.md) and [Homebrew ROMs](src/README.md).
- **Hardware hackers:** [Disassembly maps](disasm/README.md), [Host tools](tools/README.md) and [Open tasks](docs/todo.md).
- **Environment & rules:** [Host setup](setup/README.md) and [Working rules](AGENTS.md).

## Scope

We publish only original documentation, tools and homebrew source; see [LICENSE](LICENSE).
No stock firmware, commercial ROMs, extracted assets or PCB schematics belong in Git.
No affiliation with any retailer or chip vendor is implied.
