# Scanline IRQs

How to arm, acknowledge and chain mid-frame raster splits with the VT369 OneBus scanline counter.
Register definitions live in [vt_banking.toml](../hwref/regs/vt_banking.toml).

## Arming and acknowledging splits

Use the OneBus scanline IRQ registers (`VT_IRQ_*`), as firmware does ([R16]), rather than `MMC3_IRQ_*`.

1. Write `N` to `VT_IRQ_LATCH` to fire on scanline clock `N + 1` ([R19], [R27]).
2. Write any value to `VT_IRQ_RELOAD` to reload the counter.
3. Write any value to `VT_IRQ_ENABLE` to unmask the IRQ, and ensure CPU IRQs are enabled (`CLI`).
4. Inside the IRQ handler, write `VT_IRQ_DISABLE` to acknowledge and clear the interrupt.
   To chain another split on the same frame, write `VT_IRQ_LATCH`, `VT_IRQ_RELOAD` and `VT_IRQ_ENABLE` again.

Unlike on MMC3, the counter does not restart by itself (`observed`, [R27]).
If a handler writes only `VT_IRQ_DISABLE` and `VT_IRQ_ENABLE`, every following line interrupts.

```asm
; Arm a split after 64 scanlines (N = 63) during VBlank
    lda #63
    sta VT_IRQ_LATCH
    sta VT_IRQ_RELOAD
    sta VT_IRQ_ENABLE
    cli

; Minimal IRQ handler: acknowledge and swap tile base
irq_handler:
    pha
    sta VT_IRQ_DISABLE       ; ack + disarm (any value)
    lda next_tile_base
    sta VT_TILE_BASE0
    pla
    rti
```

## A12 vs. HSYNC clocking

`VT_PRG_IRQ_HSYNC` (bit 7 of `VT_PRG_CTRL`) picks what clocks the counter (`dump`, [R16], [R19]):

- **A12 clocking (`VT_PRG_IRQ_HSYNC = 0`, default):** Clocks on rising PPU A12 (`$1000`) edges, like [MMC3 IRQs].
  It needs active 2bpp rendering with BG and sprites in opposite pattern tables.
  `8×16` sprites, `PPUADDR` writes or extended tile modes can skip or add clocks.
- **HSYNC clocking (`VT_PRG_IRQ_HSYNC = 1`, VT/OneBus mode):** Clocks directly from internal horizontal sync once per scanline.
  It avoids A12 pitfalls and works cleanly with 4bpp/8bpp extended [video](video.md) modes and arbitrary sprite layouts.

## Caveats

- Do not assume NES [MMC3 IRQs] edge cases ([R10]) match VT369 silicon.
- Both clock sources gave equal counts, about 239 per frame, and none with rendering off ([R27]).
  Whether HSYNC works with BG and sprites in one pattern table is [open](todo.md).
- `VT_CPU_EXT2421` does not delay IRQs ([R27]), unlike in NintendulatorNRS ([R14]).

[MMC3 IRQs]: https://www.nesdev.org/wiki/MMC3#IRQ_Specifics "NESdev Wiki: MMC3 IRQ specifics"
[R10]: ../hwref/sources.toml "NESdev MMC3"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R27]: ../hwref/sources.toml "A6Plus console runs"
