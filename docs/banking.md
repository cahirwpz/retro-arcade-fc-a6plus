# Memory banking and scanline IRQs

How the VT369 layers outer flash bases, OneBus banking, MMC3 forwarding and CHR windows.
Register definitions live in [vt_banking.toml](../hwref/regs/vt_banking.toml), [mmc3.toml](../hwref/regs/mmc3.toml) and [vt_video.toml](../hwref/regs/vt_video.toml).
Generated `ca65` headers live in [vt_banking.inc](../src/inc/vt_banking.inc), [mmc3.inc](../src/inc/mmc3.inc) and [vt_video.inc](../src/inc/vt_video.inc).

## Layered PRG and CHR model

Three nested layers translate CPU and PPU bank numbers into linear SPI NOR addresses:

1. **Outer base (`VT_BASE`):** A 16-bit additive offset in 8 KiB units (`VT_BASE_LO`/`VT_BASE_HI`).
   It shifts PRG, CHR and SPU `extdata` together.
   Use it to place several independent programs in one flash chip.
2. **Window and PRG slots (OneBus):** `VT_PRG_CTRL` sets the PRG window from 8 KiB to 2 MiB.
   Four 8 KiB PRG slots map `PRG_ROM` (`VT_PRG_BANK0–3`); `$E000` stays fixed to the last bank.
   Setting `VT_PRG_PQ2EN` lets `VT_PRG_BANK2` move `$C000–$DFFF` instead of fixing it at `$FE`.
3. **MMC3 forwarding:** With `VT_PRG_XRWB` clear, standard MMC3 writes to `PRG_ROM` forward into OneBus registers.
   Homebrew can start as plain MMC3 without touching OneBus registers directly.

Do not assume NES MMC3 edge cases match VT369 silicon (R10).

## CHR banking and shared PRG/CHR

OneBus treats PRG and CHR as views into the same linear ROM space.
MMC3-style inner banks (`VT_CHR_BANK0–5`) combine with `VT_CHR_OUTER` and `VT_CHR_MASK`.

- **Separate CHR ROM:** Write `$00` to `VT_CHR_OUTER` and `$24` to `VT_CHR_MASK` for 32+32 KiB.
- **OneBus unified ROM:** Zero CHR size (`tester.nes`) maps CHR from bank 0 of PRG.
- **CHR-RAM modes:** `VT_BANK_CHRRAM` and `VT_MAPPER_CHRRAM` are unverified on [silicon](todo.md).

Extended packed tile modes use `VT_TILE_BASE0–3` instead; see [video](video.md).

## WRAM and scanline IRQs

`VT_WRAM` provides 8 KiB of RAM (enabled via `MMC3_WRAM_CTRL`).
On the console it stayed RAM in test 2.
That test set `VT_CPU_ROM6000` and `VT_CPU_EXT2421`, and left `VT_PRG_XRWB` clear.

Dumps R19–R22 use another setting, map ROM there and run code from it:

1. In `VT_CPU_CTRL`, set `VT_CPU_ROM6000` and clear `VT_CPU_EXT2421`.
2. Set `VT_PRG_XRWB` in `VT_PRG_CTRL`.
3. Write the 8 KiB bank to `VT_BANK6000`.

That setting is untested on the console, so a [rerun](todo.md) must try all four combinations.

Use the OneBus scanline IRQ (`VT_IRQ_*`), as R16 does, rather than the MMC3 one (`MMC3_IRQ_*`).
`VT_PRG_IRQ_HSYNC` selects HSYNC vs. A12 clocking; R14 also models a 24-cycle delay under `VT_CPU_EXT2421` ([open](todo.md)).
A latch of N splits after N + 1 lines ([R19](../hwref/sources.toml)).
