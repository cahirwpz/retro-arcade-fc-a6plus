# LCD panel

This page identifies the panel and explains what a replacement must match.
The controller family follows from the reference firmware, not a read ID.

**Table 1.** Owner's specimen, 2026-12-29

| Item | Finding | Evidence |
| --- | --- | --- |
| Flex marking | `FT32QV02BT3C24` | Observed |
| Connector | 24-contact FPC ZIF | Observed |
| Pitch | About 0.5 mm | Photo with ruler; estimate |
| Active matrix | 240 × 320, landscape use | Strong inference from R1 dump |
| Diagonal | 3.2 inch | Candidate; measure |
| Controller | ST7789 family; ST7789V candidate | Strong inference |
| Host interface | MCU 8080, 16-bit RGB565 | Strong inference |
| Physical FPC pinout | Unknown | Not measured |

The specimen shows fixed vertical lines across games. Reseating its
FPC does not change them.

That suggests damage inside the panel.
No physical failure analysis confirms the cause.

## Firmware evidence

The flash fingerprint lives in [firmware](firmware.md). Two routines parse
LCD tables at `0x07c263` and `0x0fe5b7` (owner dump: `0x07c263` and `0x0feb6a`).
The [decoder](../tools/README.md#lcd-initialization) reads the private dump.

The decoded commands match the ST7789 family (R4). The power setup,
porch control and two 14-byte gamma curves form a distinctive signature.

**Table 2.** Selected observed command facts

| Command | Data (hex) | Meaning |
| --- | --- | --- |
| 36 | 60 | MADCTL; axis swap |
| 3A | 05 | RGB565 MCU input |
| B2 | 0C 0C 00 33 33 | Porch control |
| D0 | A4 A1 | Power control |
| D6 | A1 | Gate setting in compatible variants |
| E0, E1 | 14 bytes each | Positive and negative gamma |
| 2A | 00 00 01 3F | Column range, second table |
| 2B | 00 00 00 EF | Row range |
| 2C | — | Memory write |

The first table instead ends its column range at `0x0140`.
Both indicate a landscape QVGA setup. Do not infer a 321-pixel panel.

## Host signals

Two GPIO helpers split the low and high data bytes. A separate set
of bits strobes writes and toggles command/data. These are CPU-visible
registers, not physical board pin numbers.

**Table 3.** Logical GPIO mapping inferred from code at `0x07c1e2`

| Signal | Register | Bits |
| --- | --- | --- |
| D0–D4 | `$414F` | 0–4 |
| D5–D7 | `$41E7` | 2–4 |
| D8–D10 | `$41E7` | 5–7 |
| D11–D14 | `$41EB` | 0–3 |
| D15 | `$4147` | 4 |
| WR# | `$4147` | 5 |
| CS# | `$4147` | 6 |
| D/C | `$414B` | 1 |
| RESET# | `$4147` | 1 |

The physical bus width and signal polarity await measurement.

## Replacement

Ronbo RB032D24N18B and EYA E32018S are candidates (R6, R7).
Both list QVGA, ST7789V and a 24-contact FPC at 0.5 mm pitch.
Neither is a verified drop-in replacement.

Check the supply, LED wiring, contact side, exact pinout and flex geometry.
Do not connect a candidate until these match.
