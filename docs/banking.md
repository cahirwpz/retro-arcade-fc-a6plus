# Memory banking and scanline IRQs

How the VT369 layers outer flash bases, OneBus banking, MMC3 forwarding and CHR windows.
Register definitions live in [vt_banking.toml](../regs/vt_banking.toml), [mmc3.toml](../regs/mmc3.toml) and [vt_video.toml](../regs/vt_video.toml).
Generated `ca65` headers live in [vt_banking.inc](../src/inc/vt_banking.inc), [mmc3.inc](../src/inc/mmc3.inc) and [vt_video.inc](../src/inc/vt_video.inc).

## Layered PRG and CHR model

Three nested layers translate CPU and PPU bank numbers into linear SPI NOR addresses:

1. **Outer base (`VT_BASE`):** A 16-bit additive offset in 8 KiB units (`VT_BASE_LO`/`VT_BASE_HI`).
   It shifts PRG, CHR and SPU `extdata` together.
   Stock firmware uses it to isolate loader (`$0000`), menu (`$0040`) and staged games (`$0080`).
2. **Window and PRG slots (`$4100–$410B`):** `VT_PRG_CTRL` sets the PRG window from 8 KiB to 2 MiB.
   Four 8 KiB PRG slots map `$8000–$FFFF` (`VT_PRG_BANK0–3`); `$E000` stays fixed to the last bank.
   Setting `VT_PRG_PQ2EN` lets `VT_PRG_BANK2` move `$C000–$DFFF` instead of fixing it at `$FE`.
3. **MMC3 forwarding:** With `VT_PRG_XRWB` clear, standard MMC3 writes (`$8000–$FFFF`) forward into OneBus registers.
   Homebrew can start as plain MMC3 without touching OneBus registers directly.

Do not assume NES MMC3 edge cases match VT369 silicon (R10).

## CHR banking and shared PRG/CHR

OneBus treats PRG and CHR as views into the same linear ROM space.
MMC3-style inner banks (`VT_CHR_BANK0–5`) combine with `VT_CHR_OUTER` (`$2018`) and `VT_CHR_MASK` (`$201A`).

- **Separate CHR ROM:** The launcher sets `$2018`/`$201A` so CHR follows PRG (`$00`/`$24` for 32+32 KiB).
- **OneBus unified ROM:** Zero CHR size (`tester.nes`) maps CHR from bank 0 of PRG.
- **CHR-RAM modes:** `VT_BANK_CHRRAM` (`$4105` b5) and `VT_MAPPER_CHRRAM` (`$411D` b2) are unverified on [silicon](todo.md).

Extended packed tile modes use `VT_TILE_BASE0–3` instead; see [video](video.md).

## `$6000–$7FFF` WRAM and scanline IRQs

`$6000–$7FFF` always provides 8 KiB of WRAM (enabled via MMC3 `$A001`).
ROM switching via `VT_BANK6000` (`$4112`) and `VT_CPU_ROM6000` (`$411C` b6) failed on silicon (`tester` test 2).

Stock firmware uses OneBus scanline IRQs (`$4101–$4104`), never MMC3 `$C000–$E001`.
`VT_PRG_IRQ_HSYNC` selects HSYNC vs. A12 clocking; R14 also models a 24-cycle delay under `VT_CPU_EXT2421` ([open](todo.md)).
