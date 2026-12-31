# Open tasks and questions

Everything still to measure or verify on the live console.
Linked pages explain how. When finished, update the owner page and delete here.

## First probe

- [ ] Measure the [panel](panel.md) supply, backlight and physical FPC pinout.
- [ ] Confirm the LCD controller variant or read its panel ID.
- [ ] Tap Port A bit 7 and measure the live [UART](debug.md#uart-debug-log) baud rate.

## Homebrew extensions

Run the [tester](../src/README.md) on the console for the first two items.

- [ ] Test [extended video](video.md), `$4024/$4034` DMA and [SPU](spu.md) boot (`$4162`/`$4800`).
- [ ] Probe [memory-map](memory-map.md) mirrors (`$3000–$3FFF`, `$5000–$53FF`), `$4112`/`$411C`, `$4119` and ALU (`$4130–$4137`).
- [ ] Check whether `$201E` bit 4 mutes the APU (R14); the launcher sets it for SD games.

## Open questions

- Which crystal frequency clocks the VT369 UART divider (`$057B`)?
- Does the VT03 second APU (`$4020–$4035`) produce audio alongside `$4024` DMA?
- Is `$5000–$53FF` readable, or write-only as in R14?
- Is the `$2010=$80` split palette RGB555 (R14) or VT03 12-bit (R1)?

## Open SPU questions

- Can `$4162` boot custom [VT3xx SPU](spu.md) code from RAM (`$4800`) or SPI NOR?
- Does the [SPU](spu.md) run at 21.48 MHz (R1) or 10.74 MHz (R14)?
- Is [SPU](spu.md) private RAM 2 KiB (`$0000–$07FF`, R3) or 6 KiB (`$0000–$17FF`, R1)?
- Is SPU opcode `$80` a `BRA`, and what do `$2810–$2832` do?
- How does the [SPU ROM](spu-rom.md#unclear-behavior) mix stereo and form synth voices?
