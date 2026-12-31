# Open tasks and questions

Everything still to measure or verify on the live console.
Linked pages explain how. When finished, update the owner page and delete here.

## First probe

- [ ] Measure the [panel](panel.md) supply, backlight and physical FPC pinout.
- [ ] Confirm the LCD controller variant or read its panel ID.
- [ ] Tap Port A bit 7 and measure the live [UART](debug.md#uart-debug-log) baud rate.

## Homebrew extensions

- [ ] Test VT369 4bpp/RGB555 graphics (`$2010`/`$5000`), `$4024/$4034` DMA and [SPU](spu.md) boot (`$4162`/`$4800`).
- [ ] Probe [memory-map](memory-map.md) mirrors (`$3000–$3FFF` NTRAM, `$5000–$53FF` CGRAM) and `$4112`/`$411C` (`$6000` ROM, 5.37 MHz).

## Open questions

- Which crystal frequency clocks the VT369 UART divider (`$057B`)?
- Does the VT03 second APU (`$4020–$4035`) produce audio alongside `$4024` DMA?
- Can `$4162`/`$411E` boot custom [VT3xx SPU](spu.md) code from RAM (`$4800`) or SPI NOR?
- Is [SPU](spu.md) private RAM 2 KiB (`$0000–$07FF`, R3) or 6 KiB (`$0000–$17FF`, R1)?
