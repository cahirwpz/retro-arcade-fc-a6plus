# Documentation guide

Primary audience: **homebrew authors** targeting VT369 consoles.
Secondary audience: **hardware hackers** probing boards, reversing firmware or recovering flash.

Familiarity with 6502 assembly and NES hardware ([NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki)) is assumed.
Pages directly under `docs/` describe the VT369 itself; board facts live under `docs/boards/<id>/`.
Hardware facts live in `hwref/` (generating `src/inc/`); RAM maps live in `disasm/*/*_ram.inc`.

Check [evidence labels](references.md#evidence) before trusting any claim on live hardware.

## Start here

- **Homebrew authors:** [A6Plus hardware](boards/a6plus/hardware.md), [init](boards/a6plus/init.md) and [sd-card](boards/a6plus/sd-card.md), then the VT369 SoC docs.
  Runnable examples live in [src](../src/README.md).
- **Hardware hackers:** [A6Plus](boards/a6plus/boot.md), [GB-50](boards/gb50_150/hardware.md), [recovery](recovery.md), [disasm](../disasm/README.md) and [tools](../tools/README.md).

## VT369 SoC reference

Each fact has one owner page. Reusable VT369 SoC docs live at `docs/`.

**Table 1.** VT369 core CPU, memory and banking reference

| Page | Question answered |
| --- | --- |
| [memory-map.md](memory-map.md) | Where do RAM, windows, registers and ROM sit, and what are they called? |
| [cpu.md](cpu.md) | How do I use 3× `CPU5M` speed, the mul/div unit and region flags? |
| [banking.md](banking.md) | How do `VT_BASE`, OneBus, MMC3, CHR and `$6000` banking interact? |
| [irq.md](irq.md) | How do OneBus scanline IRQs and A12 vs. HSYNC clocking work? |

**Table 2.** VT369 video and PPU reference

| Page | Question answered |
| --- | --- |
| [vram.md](vram.md) | How do I update VRAM via direct windows or bulk VRAM/OAM DMA? |
| [video.md](video.md) | Which video modes exist, and how do RGB555 palettes and pixel packing work? |
| [backgrounds.md](backgrounds.md) | How do BG tile bases and 8/10/16-bit nametables work for converters? |
| [sprites.md](sprites.md) | How do large sprites, NTRAM sprites and 128-sprite planar OAM work? |

**Table 3.** VT369 audio (SPU) reference

| Page | Question answered |
| --- | --- |
| [spu.md](spu.md) | How do I pick an audio path and control the SPU from the main CPU? |
| [spu-rom.md](spu-rom.md) | How do I call the stock on-die SPU ROM mailbox API? |
| [spu-core.md](spu-core.md) | How do I write, build and run custom code on the SPU core? |
| [spu-adpcm.md](spu-adpcm.md) | How do I encode 25-byte ADPCM frames and drive `SPU_ADPCM_*`? |

**Table 4.** VT369 storage, boot and peripherals reference

| Page | Question answered |
| --- | --- |
| [uart.md](uart.md) | How do I emit one-wire TX UART logs? |
| [sd-dma.md](sd-dma.md) | How do I read and write SD card sectors? |
| [boot-rom.md](boot-rom.md) | What runs before the external flash? |
| [peripherals.md](peripherals.md) | How do non-A6Plus boards use the ADC and serial LCD ports? |
| [recovery.md](recovery.md) | How do I de-brick a VT369 board via 24C16 I²C or 3.3 V SPI? |

## Supported boards and provenance

**Table 5.** Board profiles, console registry and project tracking

| Page | Scope |
| --- | --- |
| [boards/a6plus/hardware.md](boards/a6plus/hardware.md) | A6Plus board overview ([init](boards/a6plus/init.md), [sd-card](boards/a6plus/sd-card.md), [boot](boards/a6plus/boot.md), [firmware](boards/a6plus/firmware.md), [panel](boards/a6plus/panel.md)) |
| [boards/gb50_150/hardware.md](boards/gb50_150/hardware.md) | GB-50 Retro Station 16 MiB QSPI + SD-card overview ([firmware](boards/gb50_150/firmware.md)) |
| [boards/240in1ar/hardware.md](boards/240in1ar/hardware.md) | Touch-panel VT369 board |
| [boards/36pcase/hardware.md](boards/36pcase/hardware.md) | SPI VT369 multicart |
| [boards/rtvgc300/hardware.md](boards/rtvgc300/hardware.md) | VT389 board: memory DMA, UART receive and keys |
| [consoles.toml](../hwref/consoles.toml) | Consoles whose firmware backs our findings; MAME ([R1]) lists more |
| [todo.md](todo.md) | Open silicon behavior and hardware probing tasks |
| [references.md](references.md) | External sources, evidence labels and reference-dump rules |
| [writing.md](writing.md) | Rules for writing and structuring documentation |

[R1]: ../hwref/sources.toml "MAME VT369 driver"
