# CPU, PPU and SPU memory map

Address-space layout of the VT369 beyond standard NES regions.
The tables come from [memory.toml](../hwref/memory.toml); edit that and run `make hwref`.
`src/inc/memory.inc` defines the same names for code ([evidence labels](references.md#evidence)).

## Main CPU memory map

<!-- begin generated from hwref/memory.toml: cpu -->

**Table 1.** Main CPU address space

| Range | Name | Role | Evidence |
| --- | --- | --- | --- |
| `$0000–$0FFF` | `VT_RAM` | 4 KiB internal RAM (the NES has the first 2 KiB) | Observed on hardware |
| `$1000–$1FFF` | `VT_ONDIE_ROM` | 4 KiB on-die ROM ([SPU](spu-rom.md) + [boot](boot-rom.md)) | Observed on hardware |
| `$2000–$2007` | `PPU_REGS` | RP2C02-compatible PPU registers | Observed on hardware |
| `$2008–$207F` | `VT_PPU_REGS` | Extended [PPU](video.md), CHR [banking](banking.md) and LCDC | Dump; R16 |
| `$2100–$2103` | `VT_SPU_PORTS` | Main-CPU SPU port, role unknown | Dump; R19, R20, R21, R22 |
| `$3000–$3FFF` | `VT_WIN_NTRAM` | Direct window to PPU nametable RAM ([vram](vram.md)) | Dump; R16, R19 |
| `$4000–$401F` | `APU_REGS` | RP2A03 APU, OAM DMA and pads | Observed on hardware |
| `$4020–$403F` | `VT_DMA_REGS` | [VT DMA](vram.md); VT03 second APU removed | Dump; R16 |
| `$4100–$41FF` | `VT_SYS_REGS` | [Banking](banking.md), [CPU](cpu.md), GPIO, I²C, [UART](uart.md), [ADC and serial](peripherals.md) | Dump; R16; partly observed |
| `$4200–$43FF` | `VT_STORAGE_REGS` | [SD/MMC](sd-dma.md) and SPI NOR controllers | Dump; R16; SD part observed |
| `$4800–$4FFF` | `VT_SPU_RAM` | 2 KiB RAM shared with the [SPU](spu.md) | Observed on hardware |
| `$5000–$53FF` | `VT_WIN_CGRAM` | Direct window to RGB555 palette RAM ([video](video.md)) | Dump; R16 |
| `$5800–$59FF` | `VT_WIN_OAM` | 512-byte OAM window, write-only ([vram](vram.md)) | Emulator; R14; a VT389 has it (R21) |
| `$6000–$7FFF` | `VT_WRAM` | 8 KiB WRAM, or a [ROM bank](banking.md) | Observed on hardware; ROM bank: R19-R22 |
| `$8000–$FFFF` | `PRG_ROM` | 4×8 KiB PRG ROM; MMC3 writes forward ([banking](banking.md)) | Observed on hardware |

<!-- end generated from hwref/memory.toml: cpu -->

## PPU memory map

<!-- begin generated from hwref/memory.toml: ppu -->

**Table 2.** PPU address space

| Range | Name | Role | Evidence |
| --- | --- | --- | --- |
| `$0000–$1FFF` | `PPU_PATTERN` | Pattern tables, planes 0-1 in all modes | Observed on hardware; 2bpp |
| `$2000–$2FFF` | `PPU_NTRAM` | 2 KiB nametable RAM, selectable mirroring | Observed on hardware; 2bpp |
| `$3C00–$3FFF` | `PPU_CGRAM` | 512 RGB555 colours in extended modes | Dump; R19, R20, R21 |
| `$3F00–$3F7F` | `PPU_SPLIT_PAL_LO` | Split palette, low bytes | Dump; R16, R21 |
| `$3F00–$3F1F` | `PPU_PALETTE` | 2bpp palettes; backdrop entries mirror | Observed on hardware |
| `$3F80–$3FFF` | `PPU_SPLIT_PAL_HI` | Split palette, high bytes | Dump; R16, R21 |
| `$4000–$5FFF` | `PPU_PATTERN_HI` | VT03 4bpp pattern planes 2-3 | Unconfirmed; R3 |

<!-- end generated from hwref/memory.toml: ppu -->

## SPU memory map

<!-- begin generated from hwref/memory.toml: spu -->

**Table 3.** SPU address space

| Range | Name | Role | Evidence |
| --- | --- | --- | --- |
| `$0000–$17FF` | `SPU_PRIV_RAM` | 6 KiB private RAM: zero page, stack, buffers | Observed on hardware; R3 lists 2 KiB |
| `$1800–$1FFF` | `SPU_SHARED_RAM` | 2 KiB RAM shared with the main CPU | Observed on hardware |
| `$2100–$2832` | `SPU_REGS` | Timer, summer, decoder, DAC and DSP registers | Dump; R17; partly observed |
| `$4000–$47FF` | `SPU_ROM` | 2 KiB on-die [SPU ROM](spu-rom.md) | Observed on hardware |
| `$FFFA–$FFFB` | `SPU_VEC_NMI` | NMI vector, read from VT_SPU_VEC_NMI | Emulator; R1 |
| `$FFFC–$FFFD` | `SPU_VEC_RESET` | RESET vector, read from VT_SPU_VEC_RESET | Observed on hardware |
| `$FFFE–$FFFF` | `SPU_VEC_IRQ` | Timer IRQ vector, read from VT_SPU_VEC_IRQ | Observed on hardware |

<!-- end generated from hwref/memory.toml: spu -->

## Differences from VT docs and emulators

- `VT_STORAGE_REGS` hosts SD/MMC (verified on hardware) and SPI NOR controllers absent from R3.
- VT369 repurposed the VT18 registers at `VT_BANK6000`, `VT_XIP_BUS_CTRL` and `$4120–$412A` (R13).
- Unverified windows and registers live in [todo](todo.md).
