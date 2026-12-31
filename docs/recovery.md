# A6Plus flash recovery

Physical de-bricking procedures for an A6Plus console with corrupted SPI NOR flash.
For VT369 UART debug logging, see [uart](uart.md).
These recovery paths come from reference disassembly; live board verification is [open](todo.md).

## External 24C16 TF-slot recovery

Before touching external SPI NOR, VT369 runs its [on-die `$1800` boot ROM](boot.md#stage-0-on-die-boot-rom).
It probes Port B bits 2–3 (shared with TF) over I²C (`$4180–$4185`) for a 24C16 (`$A0/$A1`).

When a 24C16 answers, the ROM loads 2 KiB into `$0800` and runs `JMP $0808`.
No 24C16 sits on the PCB; a TF adapter runs recovery code without opening the shell.

## External 3.3 V SPI NOR flasher

Without a 24C16 adapter, a failed [`SDSYSTEM.BIN`](boot.md#firmware-updater-hazards) flash requires an external 3.3 V SPI programmer.

**Table 1.** External flash recovery parameters (reference dump; confirm on board)

| Item | Value |
| --- | --- |
| Target chip | `W25Q64JV` (8 MiB, 3.3 V SOIC-8; R1) |
| JEDEC RDID | `EF 40 17` (candidate; confirm on unit) |
| Programmer | True 3.3 V SPI tool (`flashrom` + FT232H, Pi, RP2040 or T48) |

Avoid unmodded 5 V CH341A boards on 3.3 V flash chips.
Disconnect battery and USB power before clipping onto the SOIC-8 package.

1. Read two full backups and confirm identical hashes before writing anything.
2. If in-circuit back-powering causes bus contention, hold SoC reset or desolder the chip.
3. Program in a ZIF adapter or clean clip with `flashrom -w backup.bin -v`.

Always back up your own chip before testing flash writes.
Factory revisions differ from the MAME reference [firmware](firmware.md).
