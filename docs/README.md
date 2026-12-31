# Documentation guide

Primary audience: **homebrew authors** targeting VT369 consoles.
Secondary audience: **hardware hackers** probing boards, reversing firmware or recovering flash.

Familiarity with 6502 assembly and NES hardware ([NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki)) is assumed.
These pages document VT369 and board-specific mental models, data formats and protocols.
Raw register addresses live in `src/inc/regs/`, bit masks in `src/inc/` and RAM maps in `disasm/*_ram.inc`.

Check [evidence labels](references.md#evidence) before trusting any claim on live hardware.

## Start here

- **Homebrew authors:** [hardware](hardware.md), [init](init.md) and [sd-card](sd-card.md), then the VT369 programming reference below and [src](../src/README.md).
- **Hardware hackers:** [hardware](hardware.md), [boot](boot.md) and [firmware](firmware.md), then [panel](panel.md), [recovery](recovery.md), [todo](todo.md), [disasm](../disasm/README.md) and [tools](../tools/README.md).

## All documents

Each fact has one owner page. VT369 SoC docs stay separate from concrete A6Plus board notes.

**Table 1.** VT369 SoC programming reference

| Page | Question answered |
| --- | --- |
| [memory-map.md](memory-map.md) | Where do RAM, direct PPU windows, SPU RAM and ROM sit? |
| [cpu.md](cpu.md) | How do I use 3× `CPU5M` speed, the mul/div ALU and region flags? |
| [banking.md](banking.md) | How do MMC3, OneBus (`$4100–$410B`), `VT_BASE` and CHR banking interact? |
| [vram.md](vram.md) | How do I update VRAM via direct windows or bulk VRAM/OAM DMA? |
| [video.md](video.md) | How do I prepare and display 4bpp/8bpp tiles, RGB555 and 128 sprites? |
| [spu.md](spu.md) | How do I write, build and boot custom audio code on the VT3xx SPU? |
| [spu-rom.md](spu-rom.md) | How do I prepare 25-byte ADPCM frames and use the stock SPU ROM? |
| [uart.md](uart.md) | How do I emit one-wire TX UART logs and read stock trace codes? |

**Table 2.** A6Plus console, firmware, recovery and provenance

| Page | Question answered |
| --- | --- |
| [hardware.md](hardware.md) | What is on the A6Plus console, and where should homebrew start? |
| [init.md](init.md) | What hardware state does my `RESET` vector inherit from stock firmware? |
| [sd-card.md](sd-card.md) | How do I boot `/GAMES` ROMs, use SDHC DMA safely or inject stock cards? |
| [boot.md](boot.md) | How does cold boot reach `"GAMETABL"` staging, and what bricks flash? |
| [firmware.md](firmware.md) | What is the 8 MiB flash fingerprint, layout, toolchain and specimen diff? |
| [panel.md](panel.md) | How is the A6Plus LCD driven, and what must a replacement match? |
| [recovery.md](recovery.md) | How do I de-brick a board via 24C16 TF-slot boot or 3.3 V SPI? |
| [consoles.json](consoles.json) | Which VT369/VT36x consoles exist, and how do their boards differ? |
| [todo.md](todo.md) | What SoC behavior or board measurements still need live verification? |
| [references.md](references.md) | What are the external sources and evidence labels for all claims? |
