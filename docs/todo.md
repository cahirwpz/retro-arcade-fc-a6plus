# Open tasks and questions

Everything still to measure or verify on the live console.
Linked pages explain how. When finished, update the owner page and delete here.

## First probe

- [ ] Measure the [panel](panel.md) supply, backlight and physical FPC pinout.
- [ ] Confirm the LCD controller variant or read its panel ID.
- [ ] Tap Port A bit 7 and measure the live [UART](debug.md#uart-debug-log) baud rate.

## Homebrew extensions

Run the [tester](../src/README.md) on the console for these items.

- [ ] Test [extended video](video.md) (tests 5–6) and `$4024/$4034` DMA (test 4).
- [ ] Probe [memory-map](memory-map.md) mirrors (`$3000–$3FFF`, `$5000–$53FF`), `$4119` and ALU (`$4130–$4137`).
- [ ] Check whether `$201E` bit 4 mutes the APU (test 7); the launcher sets it.
- [ ] Match the printed buttons to pad bits (test 10); the owner reports a mismatch.

## Open questions

- Which crystal frequency clocks the VT369 UART divider (`$057B`)?
- Does the VT03 second APU (`$4020–$4035`) produce audio alongside `$4024` DMA?
- Is `$5000–$53FF` readable, or write-only as in R14?
- Is the `$2010=$80` split palette RGB555 (R14) or VT03 12-bit (R1)?

## Open SPU questions

- What do SPU registers `$2810–$2832` do?
- How does the [SPU](spu-rom.md#unclear-behavior) form synth voices?
- Do SPU flash reads wrap (R14) or carry (R1) at a bank end?
- Which SPU instructions take fewer cycles than on a 6502?
- Does the [SPU ROM driver](spu-rom.md) play samples as its code suggests?
