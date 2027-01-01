# CPU, PPU and SPU memory map

Address-space layout of the VT369 beyond standard NES regions.
[memory.toml](../hwref/memory.toml) lists every region with its range and [evidence](references.md#evidence).
`src/inc/memory.inc` and `src/inc/spu_hw.inc` define the same names for code.

## Main CPU

The NES layout stays, and the VT369 fills its gaps:

- **RAM:** `VT_RAM` is 4 KiB where the NES mirrors 2 KiB.
- **On-die ROM:** `VT_ONDIE_ROM` follows it, with an [SPU](spu-rom.md) half and a [boot](boot-rom.md) half.
- **Registers:** Extended [PPU](video.md) registers follow the NES ones.
  [DMA](vram.md), [banking](banking.md), system and [storage](sd-dma.md) registers follow the APU.
- **Shared RAM:** `VT_SPU_RAM` is the mailbox to the [SPU](spu.md).
- **Windows:** `VT_WIN_NTRAM`, `VT_WIN_CGRAM` and `VT_WIN_OAM` reach [video memory](vram.md) without `PPUADDR`.
- **Cartridge space:** `VT_WRAM` can also show a [ROM bank](banking.md), and `PRG_ROM` has four 8 KiB banks.

## PPU

Pattern tables, nametables and the 2bpp palette stay where the NES has them.
Extended modes use `PPU_CGRAM` for 512 RGB555 [colours](video.md), which overlaps the NES palette.
The split palette puts low and high colour bytes in `PPU_SPLIT_PAL_LO` and `PPU_SPLIT_PAL_HI`.

## SPU

The SPU has its own bus: `SPU_PRIV_RAM`, `SPU_SHARED_RAM`, `SPU_REGS` and `SPU_ROM`.
The main CPU sees only the shared RAM, as `VT_SPU_RAM`, and the ROM, as `VT_SPU_ROM_IMAGE`.
The main CPU sets the SPU vectors at the end of shared RAM.

## Differences from VT docs and emulators

- `VT_STORAGE_REGS` hosts SD/MMC (verified on hardware) and SPI NOR controllers absent from R3.
- VT369 repurposed the VT18 registers at `VT_BANK6000`, `VT_XIP_BUS_CTRL` and `$4120–$412A` (R13).
- Unverified windows and registers live in [todo](todo.md).
