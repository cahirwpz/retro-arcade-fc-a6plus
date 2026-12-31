# Documentation guide

Primary audience: **homebrew authors** targeting VT369 consoles.
Secondary audience: **hardware hackers** probing boards, reversing firmware or recovering flash.

Familiarity with 6502 assembly and NES hardware ([NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki)) is assumed.
These pages cover VT369 mental models, data formats and board protocols.
Register definitions live in `regs/*.toml` (generating `src/inc/`); RAM maps live in `disasm/*/*_ram.inc`.

Check [evidence labels](references.md#evidence) before trusting any claim on live hardware.

## Start here

- **Homebrew authors:** [A6Plus hardware](boards/a6plus/hardware.md), [init](boards/a6plus/init.md) and [sd-card](boards/a6plus/sd-card.md), then the VT369 SoC docs and [src](../src/README.md).
- **Hardware hackers:** [consoles.json](consoles.json), [A6Plus](boards/a6plus/boot.md), [GB-50](boards/gb50_150/hardware.md), [recovery](recovery.md), [disasm](../disasm/README.md) and [tools](../tools/README.md).

## VT369 SoC reference

Each fact has one owner page. Reusable VT369 SoC docs live at `docs/`.

**Table 1.** VT369 SoC programming and recovery reference

| Page | Question answered |
| --- | --- |
| [memory-map.md](memory-map.md) | Where do RAM, direct PPU windows, SPU RAM and ROM sit? |
| [cpu.md](cpu.md) | How do I use 3× `CPU5M` speed, the mul/div unit and region flags? |
| [banking.md](banking.md) | How do MMC3, OneBus (`$4100–$410B`), `VT_BASE` and CHR banking interact? |
| [vram.md](vram.md) | How do I update VRAM via direct windows or bulk VRAM/OAM DMA? |
| [video.md](video.md) | How do I prepare and display 4bpp/8bpp tiles, RGB555 and 128 sprites? |
| [spu.md](spu.md) | How do I write, build and boot custom audio code on the VT3xx SPU? |
| [spu-rom.md](spu-rom.md) | How do I prepare 25-byte ADPCM frames and use the stock SPU ROM? |
| [uart.md](uart.md) | How do I emit one-wire TX UART logs and read stock trace codes? |
| [recovery.md](recovery.md) | How do I de-brick a VT369 board via 24C16 I²C or 3.3 V SPI? |

## Supported boards and provenance

Board-specific docs live under `docs/boards/<id>/`.

**Table 2.** Board profiles, console registry and project tracking

| Page | Scope |
| --- | --- |
| [boards/a6plus/hardware.md](boards/a6plus/hardware.md) | A6Plus board overview ([init](boards/a6plus/init.md), [sd-card](boards/a6plus/sd-card.md), [boot](boards/a6plus/boot.md), [firmware](boards/a6plus/firmware.md), [panel](boards/a6plus/panel.md)) |
| [boards/gb50_150/hardware.md](boards/gb50_150/hardware.md) | GB-50 Retro Station 16 MiB QSPI + SD-card board profile |
| [consoles.json](consoles.json) | Machine-readable VT369/VT36x console registry (100 entries) |
| [todo.md](todo.md) | Open silicon behavior and hardware probing tasks |
| [references.md](references.md) | External sources and evidence labels for all claims |
