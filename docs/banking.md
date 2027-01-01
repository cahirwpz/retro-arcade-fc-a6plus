# Memory banking and scanline IRQs

How the VT369 layers outer flash bases, [OneBus] banking, [MMC3] forwarding and CHR windows.
Register definitions live in [vt_banking.toml](../hwref/regs/vt_banking.toml), [mmc3.toml](../hwref/regs/mmc3.toml) and [vt_video.toml](../hwref/regs/vt_video.toml).

## Layered PRG and CHR model

Three nested layers translate CPU and PPU bank numbers into linear SPI NOR flash addresses:

```mermaid
flowchart LR
  MMC3["MMC3 writes to PRG_ROM\n(when VT_PRG_XRWB = 0)"] --> OB["OneBus window & slots\nVT_PRG_CTRL, VT_PRG_BANK0..3\nVT_CHR_OUTER/MASK, VT_CHR_BANK0..5"]
  OB --> BASE["Outer base (VT_BASE_LO/HI)\n+ additive 8 KiB offset"]
  BASE --> FLASH["Linear SPI NOR flash\n(PRG, CHR and SPU extdata)"]
```

1. **Outer base (`VT_BASE`):** A 16-bit additive offset in 8 KiB units (`VT_BASE_LO`/`VT_BASE_HI`).
   It shifts PRG, CHR and SPU `extdata` together, placing several programs in one flash chip.
2. **Window and PRG slots (OneBus):** `VT_PRG_CTRL` sets the PRG window from 8 KiB to 2 MiB.
   Four 8 KiB slots map `PRG_ROM` (`VT_PRG_BANK0–3`); `$E000` stays fixed to the last bank.
   Setting `VT_PRG_PQ2EN` lets `VT_PRG_BANK2` move `$C000–$DFFF` instead of fixing it at `$FE`.
3. **MMC3 forwarding:** With `VT_PRG_XRWB` clear, standard MMC3 writes to `PRG_ROM` forward into OneBus registers.
   Homebrew can start as plain MMC3 without touching OneBus registers directly.

## CHR banking and shared PRG/CHR

OneBus treats PRG and CHR as views into one linear ROM space.
MMC3-style inner banks (`VT_CHR_BANK0–5`) combine with `VT_CHR_OUTER` and `VT_CHR_MASK`.

- **Separate CHR ROM:** Write `$00` to `VT_CHR_OUTER` and `$24` to `VT_CHR_MASK` for 32+32 KiB.
  Here `$24` selects a 32 KiB window (`VT_CHR_32K`) starting at 1 KiB bank `$20`.
- **Unified ROM (zero CHR):** Leave CHR size at 0 to fetch tiles from PRG bank 0.
- **Extended tile modes:** Packed 4bpp/8bpp modes use `VT_TILE_BASE0–3` instead; see [video](video.md).

## WRAM and scanline IRQs

Enable 8 KiB of RAM at `VT_WRAM` via `MMC3_WRAM_CTRL`.
To map an 8 KiB ROM bank there instead, reference dumps ([R19]–[R22]) run this sequence:

1. In `VT_CPU_CTRL`, set `VT_CPU_ROM6000` and clear `VT_CPU_EXT2421`.
2. Set `VT_PRG_XRWB` in `VT_PRG_CTRL`.
3. Write the 8 KiB bank number to `VT_BANK6000`.

Use the OneBus scanline IRQ (`VT_IRQ_*`), as the A6Plus firmware ([R16]) does, rather than `MMC3_IRQ_*`.
A latch value of N triggers a split after N + 1 scanlines (`240in1ar` dump, [R19]).
`VT_PRG_IRQ_HSYNC` selects HSYNC instead of A12 clocking.

## Caveats

- Do not assume NES MMC3 edge cases ([R10]) match VT369 silicon.
- On live A6Plus silicon, `VT_WRAM` stayed RAM with `VT_CPU_ROM6000` and `VT_CPU_EXT2421` set and `VT_PRG_XRWB` clear.
  Testing all four `VT_CPU_EXT2421`/`VT_PRG_XRWB` combinations remains [open](todo.md).
- `VT_BANK_CHRRAM`, `VT_MAPPER_CHRRAM`, `VT_PRG_IRQ_HSYNC` and the NintendulatorNRS ([R14]) 24-cycle IRQ delay under `VT_CPU_EXT2421` remain [open](todo.md).

[MMC3]: https://www.nesdev.org/wiki/MMC3 "NESdev Wiki: MMC3"
[OneBus]: https://www.nesdev.org/wiki/NES_2.0_Mapper_256 "NESdev Wiki: NES 2.0 Mapper 256 (OneBus)"
[R10]: ../hwref/sources.toml "NESdev MMC3"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R22]: ../hwref/sources.toml "denv150 reference flash dump"
