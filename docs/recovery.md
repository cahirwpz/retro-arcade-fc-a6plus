# VT369 flash recovery

Physical de-bricking procedures for VT369 boards with corrupted SPI NOR flash.
These recovery paths come from on-die boot ROM dumps; live board verification is [open](todo.md).

## External 24C16 I²C recovery

Before touching external SPI NOR, VT369 runs its [on-die boot ROM](boot-rom.md).
Both observed revisions (`vt369_std` and `vt369_otp`) probe the hardware I²C port (`VT_I2C_*`) for a 24C16 (`$A0/$A1`).

Only the pin-mux differs: `VT_PINMUX_B` on `vt369_otp` (Port B bits 2–3) vs. `VT_PINMUX_F` on `vt369_std`.
Both also change `VT_PERIPH_MUX`.

When a 24C16 answers, the ROM loads 2 KiB into `$0800` and runs `JMP $0808`.
Where those pins reach a TF slot, a 24C16 adapter avoids opening the shell.

## External 3.3 V SPI NOR flasher

Without a 24C16 adapter, a bad flash write requires an external 3.3 V SPI programmer.

**Table 1.** External flash recovery parameters (reference dumps; confirm on board)

| Item | Value |
| --- | --- |
| Target chip | 3.3 V SOIC-8 SPI NOR, such as `W25Q64JV` or `W25Q128JV` |
| JEDEC RDID | `EF 40 17` (`W25Q64JV`) or `EF 40 18` (`W25Q128JV`) |
| Programmer | True 3.3 V SPI tool (`flashrom` + FT232H, Pi, RP2040 or T48) |

Avoid unmodded 5 V CH341A boards on 3.3 V flash chips.
Disconnect battery and USB power before clipping onto the SOIC-8 package.

1. Read two full backups and confirm identical hashes before writing anything.
2. If in-circuit back-powering causes bus contention, hold SoC reset or desolder the chip.
3. Program in a ZIF adapter or clean clip with `flashrom -w backup.bin -v`.

Always back up your own chip before testing flash writes.
Factory revisions of one board can differ from its reference dump.
