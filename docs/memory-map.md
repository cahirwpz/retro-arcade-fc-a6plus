# CPU, PPU and SPU memory map

Address-space layout of the VT369 beyond standard NES regions.
[memory.toml](../hwref/memory.toml) lists every region with its exact address range and [evidence](references.md#evidence).

```mermaid
flowchart LR
  subgraph CPU["Main CPU bus"]
    RAM["VT_RAM (4 KiB)"]
    ONDIE["VT_ONDIE_ROM (4 KiB)"]
    REGS["PPU / VT / APU / DMA / Sys / Storage regs"]
    WNTRAM["VT_WIN_NTRAM"]
    WSPU["VT_SPU_RAM (2 KiB)"]
    WCGRAM["VT_WIN_CGRAM"]
    WOAM["VT_WIN_OAM"]
    WRAM["VT_WRAM (8 KiB)"]
    PRG["PRG_ROM (4 x 8 KiB)"]
  end

  subgraph PPU["PPU bus"]
    PAT["PPU_PATTERN"]
    NTRAM["PPU_NTRAM (2 KiB)"]
    CGRAM["PPU_CGRAM (512 RGB555)"]
  end

  subgraph SPU["SPU bus"]
    SPRIV["SPU_PRIV_RAM (6 KiB)"]
    SSHARED["SPU_SHARED_RAM (2 KiB)"]
    SREGS["SPU_REGS"]
    SROM["SPU_ROM (2 KiB)"]
  end

  WNTRAM <--> NTRAM
  WCGRAM <--> CGRAM
  WSPU <--> SSHARED
  ONDIE -.->|"SPU half"| SROM
```

## Main CPU

The NES layout stays, and the VT369 fills its gaps:

- **RAM:** `VT_RAM` gives 4 KiB where the NES mirrors 2 KiB.
- **On-die ROM:** `VT_ONDIE_ROM` holds an [SPU](spu-rom.md) half and a [boot](boot-rom.md) half.
- **Registers:** Extended [PPU](video.md) registers follow NES PPU ports; [DMA](vram.md), [banking](banking.md), system and [storage](sd-dma.md) follow APU.
- **Shared RAM:** `VT_SPU_RAM` is the 2 KiB mailbox to the [SPU](spu.md).
- **Windows:** `VT_WIN_NTRAM`, `VT_WIN_CGRAM` and `VT_WIN_OAM` reach [video memory](vram.md) without `PPUADDR`.
- **Cartridge space:** `VT_WRAM` can also map a [ROM bank](banking.md); `PRG_ROM` holds four 8 KiB banks.

## PPU

Pattern tables, nametables and the 2bpp palette stay where the NES places them.
Extended modes use `PPU_CGRAM` for 512 RGB555 [colours](video.md), overlapping the NES palette.
The split palette stores low and high colour bytes in `PPU_SPLIT_PAL_LO` and `PPU_SPLIT_PAL_HI`.

## SPU

The SPU has its own isolated bus: `SPU_PRIV_RAM`, `SPU_SHARED_RAM`, `SPU_REGS` and `SPU_ROM`.
The main CPU sees only `SPU_SHARED_RAM` (as `VT_SPU_RAM`) and `SPU_ROM` (as `VT_SPU_ROM_IMAGE`).
The main CPU writes SPU vectors at the top of shared RAM before releasing reset.

## Caveats

- `VT_STORAGE_REGS` hosts SD/MMC (verified on hardware) and SPI NOR controllers absent from NESdev VT docs ([R3]).
- VT369 repurposed VT18 registers (`VT_BANK6000`, `VT_XIP_BUS_CTRL` and `$4120–$412A` from VT18 docs, [R13]).
- Unverified windows and registers are tracked in [todo](todo.md).

[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
