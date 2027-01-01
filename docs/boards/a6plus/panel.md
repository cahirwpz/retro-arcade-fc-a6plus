# A6Plus LCD panel

Hardware-hacking and repair notes for the A6Plus display panel and replacement candidates.
Stock firmware initializes the LCD before game handoff ([init](init.md)), so homebrew inherits a live screen.
Register definitions live in [vt_lcdc.toml](../../../hwref/regs/vt_lcdc.toml) and [vt_gpio.toml](../../../hwref/regs/vt_gpio.toml).

**Table 1.** Owner's specimen, 2026-12-29

| Item | Finding | Evidence |
| --- | --- | --- |
| Flex marking | `FT32QV02BT3C24` | `observed` |
| Connector | 24-contact FPC ZIF | `observed` |
| Pitch | About 0.5 mm (photo with ruler) | `unconfirmed` |
| Active matrix | 240 × 320, landscape (A6Plus dump [R16]) | `dump` |
| Diagonal | 3.2 inch (candidate; measure) | `unconfirmed` |
| Controller | ST7789 family; ST7789V candidate (strong inference) | `unconfirmed` |
| Host interface | MCU 8080, 16-bit RGB565 (strong inference) | `unconfirmed` |
| Physical FPC pinout | Unknown (not measured) | `unconfirmed` |

The specimen shows fixed vertical lines across games; reseating its FPC does not change them.
That suggests internal panel damage, though no physical failure analysis confirms the cause.

## Firmware initialization model

Two routines parse LCD tables at `0x07c263` and `0x0fe5b7` (owner dump: `0x07c263`, `0x0feb6a`).
Table 2 lists their main commands; flash identity lives in [firmware](firmware.md).

During init, helpers bit-bang a 16-bit 8080 bus across Ports A, B, C, E and F.
Afterward, firmware switches pin-muxes to the VT369 LCDC for continuous scanout and enables backlight (`VT_BL_CTRL`).
Physical bus width and signal polarity await board measurement ([todo](../../todo.md)).

The decoded command signature—power setup, porch control and two 14-byte gamma curves—matches the ST7789V datasheet ([R4]).

**Table 2.** Selected ST7789 init commands (`dump`, [R16])

| Command | Data (hex) | Meaning |
| --- | --- | --- |
| 36 | 60 | MADCTL; axis swap |
| 3A | 05 | RGB565 MCU input |
| B2 | 0C 0C 00 33 33 | Porch control |
| D0 | A4 A1 | Power control |
| D6 | A1 | Gate setting in compatible variants |
| E0, E1 | 14 bytes each | Positive and negative gamma |
| 2A | 00 00 01 3F | Column range, second table (`0x0140` in first) |
| 2B | 00 00 00 EF | Row range |
| 2C | — | Memory write |

Both tables describe a landscape QVGA panel; do not infer a 321-pixel width from `0x0140`.

## Replacement

Ronbo RB032D24N18B ([R6]) and EYA E32018S ([R7]) are unverified candidates.
Both list QVGA, ST7789V and a 24-contact 0.5 mm FPC, but neither is confirmed drop-in.

Verify supply rails, LED wiring, contact side, exact pinout and flex geometry before connecting a candidate.

[R4]: ../../../hwref/sources.toml "Sitronix ST7789V datasheet"
[R6]: ../../../hwref/sources.toml "Ronbo RB032D24N18B panel"
[R7]: ../../../hwref/sources.toml "EYA E32018S panel"
[R16]: ../../../hwref/sources.toml "A6Plus reference flash dump"
