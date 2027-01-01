# CPU, PPU and SPU memory map

Logical address spaces of the VT369 and the physical memories or flash backing each window.
[memory.toml](../hwref/memory.toml) is the authoritative table of region bounds and [evidence](references.md#evidence).

## Main CPU

The NES layout stays; VT369 fills its gaps with SRAM, on-die ROM, MMIO and direct windows:

```text
Main CPU logical space ($0000-$FFFF, 64 KiB)
Logical range    Size    Region                   Backing physical / system resource
$0000-$0FFF   +----------------------------------+
              |  4 KiB   VT_RAM                  | Internal 4 KiB SRAM (NES = $0000-$07FF)
$1000-$17FF   +----------------------------------+
              |  2 KiB   VT_SPU_ROM_IMAGE        | On-die 4 KiB ROM, lower half (= SPU $4000)
$1800-$1FFF   + - - - - - - - - - - - - - - - - -+
              |  2 KiB   VT_BOOT_ROM             | On-die 4 KiB ROM, upper half (boot ROM)
$2000-$207F   +----------------------------------+
              | 128 B    PPU_REGS / VT_PPU_REGS  | MMIO: $2000-$2007 NES, $2008-$207F VT/LCDC
$2080-$20FF   |  :: unmapped / PPU mirror ::     |
$2100-$2103   +----------------------------------+
              |   4 B    VT_SPU_PORTS            | MMIO: main-CPU SPU port (role unknown)
$2104-$2FFF   |  :: unmapped (~3.7 KiB) ::       |
$3000-$3FFF   +----------------------------------+
              |  4 KiB   VT_WIN_NTRAM            | Window <-> PPU $2000-$2FFF (2 KiB NTRAM)
$4000-$403F   +----------------------------------+
              |  64 B    APU_REGS / VT_DMA_REGS  | MMIO: $4000-$401F APU, $4020-$403F VT DMA
$4040-$40FF   |  :: unmapped (192 B) ::          |
$4100-$41FF   +----------------------------------+
              | 256 B    VT_SYS_REGS             | MMIO: banking, CPU, ALU, GPIO, UART, ADC
$4200-$43FF   +----------------------------------+
              | 512 B    VT_STORAGE_REGS         | MMIO: SD/MMC and SPI NOR controllers
$4400-$47FF   |  :: unmapped (1 KiB) ::          |
$4800-$4FFF   +----------------------------------+
              |  2 KiB   VT_SPU_RAM              | Window <-> SPU $1800-$1FFF (shared SRAM)
$5000-$53FF   +----------------------------------+
              |  1 KiB   VT_WIN_CGRAM            | Window <-> PPU $3C00-$3FFF (RGB555 CGRAM)
$5400-$57FF   |  :: unmapped (1 KiB) ::          |
$5800-$59FF   +----------------------------------+
              | 512 B    VT_WIN_OAM              | Window -> 512 B OAM (unverified, R14)
$5A00-$5FFF   |  :: unmapped (1.5 KiB) ::        |
$6000-$7FFF   +----------------------------------+
              |  8 KiB   VT_WRAM                 | 8 KiB SRAM, or banked flash (VT_BANK6000)
              |                                  |
$8000-$FFFF   +----------------------------------+
              |                                  |
              | 32 KiB   PRG_ROM (4 x 8 KiB)     | Banked external SPI NOR (VT_BASE + OneBus)
              |                                  |
              +----------------------------------+
```

See [vram](vram.md) for direct windows and DMA, [banking](banking.md) for `VT_WRAM`/`PRG_ROM` mapping, and [sd-dma](sd-dma.md) for storage MMIO.

## PPU

```text
PPU logical space ($0000-$5FFF)
Logical range    Size    Region                   Backing physical / system resource
$0000-$1FFF   +----------------------------------+
              |  8 KiB   PPU_PATTERN             | Banked external SPI NOR (2bpp planes 0-1)
              |          ($0000/$1000 tables)    |
$2000-$2FFF   +----------------------------------+
              |  4 KiB   PPU_NTRAM               | 2 KiB internal NTRAM SRAM, mirrored
              |                                  | (= CPU $3000-$3FFF)
$3000-$3BFF   |  :: unmapped / NTRAM mirror ::   |
$3C00-$3FFF   +----------------------------------+
              |  1 KiB   PPU_CGRAM               | 1 KiB palette SRAM: 512 RGB555 (= CPU $5000)
              |          ($3F00-$3F1F NES 2bpp;  | overlaps 2bpp palette and split palette
              |           $3F00/$3F80 split pal) | (PPU_SPLIT_PAL_LO / PPU_SPLIT_PAL_HI)
$4000-$5FFF   +----------------------------------+
              |  8 KiB   PPU_PATTERN_HI          | VT03 4bpp planes 2-3 (unconfirmed, R3)
              +----------------------------------+
```

Extended packed 4bpp/8bpp tiles fetch directly from external flash via `VT_TILE_BASE0–3`; see [video](video.md).

## SPU

The SPU has an isolated 64 KiB address space separated from main RAM, PPU and storage:

```text
SPU logical space ($0000-$FFFF, 64 KiB)
Logical range    Size    Region                   Backing physical / system resource
$0000-$17FF   +----------------------------------+
              |  6 KiB   SPU_PRIV_RAM            | 6 KiB SPU-private SRAM (ZP, stack, buffers)
$1800-$1FFF   +----------------------------------+
              |  2 KiB   SPU_SHARED_RAM          | 2 KiB shared SRAM (= CPU $4800-$4FFF)
              |          ($1FF8-$1FFD vec slots) |
$2000-$20FF   |  :: unmapped (256 B) ::          |
$2100-$2832   +----------------------------------+
              | ~1.8 KiB SPU_REGS                | MMIO: timer, summer, ADPCM, DACs, DSP
$2833-$3FFF   |  :: unmapped (~6 KiB) ::         |
$4000-$47FF   +----------------------------------+
              |  2 KiB   SPU_ROM                 | On-die 4 KiB ROM, lower half (= CPU $1000)
$4800-$FFF9   |  :: unmapped (~46 KiB) ::        |
              |                                  |
$FFFA-$FFFF   +----------------------------------+
              |   6 B    SPU_VEC_NMI/RESET/IRQ   | Hardware vectors from top of SPU_SHARED_RAM
              +----------------------------------+

Separate read-only flash bus (not mapped into $0000-$FFFF):
  extdata ($000000-$FFFFFF, 24-bit) -> External SPI NOR starting at VT_BASE (spu_ldabank_*)
```

See [spu](spu.md) (host bridge), [spu-core](spu-core.md) (custom code) and [spu-rom](spu-rom.md) (stock ROM).

## Caveats

- `VT_STORAGE_REGS` hosts SD/MMC (`observed`) and SPI NOR controllers absent from NESdev VT docs ([R3]).
- VT369 repurposed VT18 registers (`VT_BANK6000`, `VT_XIP_BUS_CTRL` and `$4120–$412A` from VT18 docs, [R13]).
- Unverified windows (`VT_WIN_OAM` in NintendulatorNRS [R14], `PPU_PATTERN_HI` in [R3]) remain [open](todo.md).

[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
