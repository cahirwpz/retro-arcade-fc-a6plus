# Open tasks and questions

Everything still to measure or verify on the live console.
Linked pages explain how. When finished, update the owner page and delete here.

## First probe

- [ ] Measure the [panel](panel.md) supply, backlight and physical FPC pinout.
- [ ] Confirm the LCD controller variant or read its panel ID.
- [ ] Tap Port A bit 7 and measure the live [UART](debug.md#uart-debug-log) baud rate.

## Flash and recovery

- [ ] Save two matching offline backups of the owner's [SPI NOR](debug.md#de-bricking-spi-nor).
- [ ] Compare the owner's flash fingerprint against [firmware](firmware.md).
- [ ] Confirm `0x100000–0x1FFFFF` [staging and cache](boot.md#staging-and-gametabl-cache) writes on hardware.

## Card and homebrew

- [ ] Confirm the reference [card](sd-card.md) works on the owner's revision.
- [ ] Test one injected MMC3 ROM and the `/GAMES` browser on a spare card.
- [ ] Measure VT369-specific register behavior before defining a homebrew runtime.

## Open questions

- Which crystal frequency clocks the VT369 UART divider (`$057B`)?
- Does reading CPU `$1000–$1FFF` over UART confirm VT369 internal mask ROM?
- Does the VT03 second APU (`$4020–$4035`) produce audio alongside `$4024` DMA?
- What is the hardware device on bit-banged I²C `$E0/$E1` (reg `$C1`)?
- Does the physical board match the MAME reference panel table and I²C stubs?
