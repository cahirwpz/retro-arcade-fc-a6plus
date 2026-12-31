# Open tasks and questions

Everything still to measure or verify on the live console.
Linked pages explain how. When finished, update the owner page and delete here.

## First probe

- [ ] Measure the [panel](panel.md) supply, backlight and physical FPC pinout.
- [ ] Confirm the LCD controller variant or read its panel ID.
- [ ] Tap Port A bit 7 and measure the live [UART](debug.md#uart-debug-log) baud rate.

## Flash and recovery

- [ ] Save a second matching offline backup of the owner's [SPI NOR](debug.md#de-bricking-spi-nor).

## Card and homebrew

- [ ] Confirm the reference [card](sd-card.md) works on the owner's revision.
- [ ] Test one injected MMC3 ROM into a stock card slot.
- [ ] Measure VT369-specific register behavior before defining a homebrew runtime.

## Open questions

- Which crystal frequency clocks the VT369 UART divider (`$057B`)?
- Does the VT03 second APU (`$4020–$4035`) produce audio alongside `$4024` DMA?
- Can `$4162`/`$411E` boot custom [VT3xx SPU](spu.md) code from RAM (`$4800`) or SPI NOR?
- What is the hardware device on bit-banged I²C `$E0/$E1` (reg `$C1`)?
- Dump live regs `$08`, `$09` and the 60-byte `$C1` payload from I²C `$E0/$E1`.
