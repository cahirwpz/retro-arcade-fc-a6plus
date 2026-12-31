# VT369 flash recovery

Physical de-bricking procedures for VT369 boards with corrupted SPI NOR flash.
For VT369 UART debug logging, see [uart](uart.md).
These recovery paths come from on-die boot ROM dumps; live board verification is [open](todo.md).

## External 24C16 I²C recovery

Before touching external SPI NOR, VT369 runs its [on-die `$1800` boot ROM](boards/a6plus/boot.md#stage-0-on-die-boot-rom).
Both observed revisions (`vt369_std` and `vt369_otp`) probe `$4180–$4185` over I²C for a 24C16 (`$A0/$A1`).

Only the pin-mux differs: `$4156/$415E` on `vt369_otp` (Port B bits 2–3) vs. `$415B/$415E` on `vt369_std`.
When a 24C16 answers, the ROM loads 2 KiB into `$0800` and runs `JMP $0808`.
On TF-slot boards, a 24C16 TF adapter can run recovery code without opening the shell.

## External 3.3 V SPI NOR flasher

Without a 24C16 adapter, a failed [`SDSYSTEM.BIN`](boards/a6plus/boot.md#firmware-updater-hazards) flash requires an external 3.3 V SPI programmer.

**Table 1.** External flash recovery parameters (reference dumps; confirm on board)

| Item | Value |
| --- | --- |
| Target chip | 3.3 V SOIC-8 SPI NOR (A6Plus `W25Q64JV`, GB-50 `W25Q128JV`) |
| JEDEC RDID | `EF 40 17` (`W25Q64JV`) or `EF 40 18` (`W25Q128JV`) |
| Programmer | True 3.3 V SPI tool (`flashrom` + FT232H, Pi, RP2040 or T48) |

Avoid unmodded 5 V CH341A boards on 3.3 V flash chips.
Disconnect battery and USB power before clipping onto the SOIC-8 package.

1. Read two full backups and confirm identical hashes before writing anything.
2. If in-circuit back-powering causes bus contention, hold SoC reset or desolder the chip.
3. Program in a ZIF adapter or clean clip with `flashrom -w backup.bin -v`.

Always back up your own chip before testing flash writes.
Factory revisions differ from reference [A6Plus firmware](boards/a6plus/firmware.md).
