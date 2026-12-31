# Debug UART and flash recovery

UART debug telemetry and external SPI NOR de-bricking steps for the A6Plus.
Register behavior comes from reference disassembly; live probing is open.

## UART debug log

The cold-boot loader opens a TX-only UART on `$4198–$419D`.
It muxes GPIO Port A bit 7 as TX (`$4155 |= $80`, `$4144 |= $80`).
No mapped routine reads UART RX or offers an interactive monitor.

**Table 1.** UART configuration in `bank_3e:uart_init` (observed in dump)

| Register | Value | Meaning (inferred) |
| --- | --- | --- |
| `$4199` | `$88` | Mode/enable; read bit 1 for TX ready |
| `$419A`, `$419B` | `$7B`, `$05` | 16-bit baud divider `$057B` (1403; +1 = 1404) |
| `$4198` | `$00` | Control / IRQ disable |
| `$419D` | TX byte | Transmit data register (`uart_putc`) |

Divider `1404` matches the 27 MHz clock family within 0.2%.
Candidate rates are 9600 (13.5 MHz), 19200 (27 MHz), 38400 (54 MHz)
and 115200 (162 MHz). Measure on live hardware with a logic analyzer.

### Stock telemetry

- **Boot and FAT (`bank_3f:cc65_printf`):** Emits `\r\n`, dots per SD
  `ACMD41` retry and FAT16/32 sector metrics.
- **SPI erase (`ram_6000:ram_uart_putc`):** Emits `'6'` (iNES), `'0'`
  (`SDSYSTEM.BIN`), `'1'` (raw) and `'2'` (done).
- **SPI write and launch:** Emits `'8'` (iNES), `'3'` (raw), `'4'`
  (page pair done) and `'5'` (`launch_alt`).
- **Unused helper (`bank_3e:uart_hexdump`):** Dead code dumps 256 bytes of
  `$7A00` in uppercase hex.

Homebrew ROMs in [src](../src/README.md) can drive `$4198–$419D` directly.
That provides one-wire debug output even while the [panel](panel.md) is offline.

## De-bricking SPI NOR

VT369 runs its [on-die boot ROM](boot.md#stage-0-on-die-boot-rom)
before external SPI NOR.
It probes Port B bits 2–3 (shared with TF) for an external 24C16 EEPROM (`$A0/$A1`).
If one answers, it loads 2 KiB into `$0800` and runs `JMP $0808`.

Without a 24C16 recovery adapter, a failed
[`SDSYSTEM.BIN`](boot.md#firmware-updater-hazards) flash requires an
external 3.3 V SPI programmer.

**Table 2.** External flash recovery parameters (reference dump; verify on board)

| Item | Value |
| --- | --- |
| Target chip | `W25Q64JV` (8 MiB, 3.3 V SOIC-8; R1) |
| JEDEC RDID | `EF 40 17` (candidate; confirm on unit) |
| Programmer | True 3.3 V SPI tool (`flashrom` + FT232H, Pi, RP2040 or T48) |

Avoid unmodded 5 V CH341A boards on 3.3 V flash chips.
Disconnect battery and USB power before clipping onto the SOIC-8 package.

1. Read two full backups and confirm identical hashes before any write.
2. If in-circuit back-powering causes bus contention, hold SoC reset or desolder.
3. Program in a ZIF adapter or clean clip with `flashrom -w backup.bin -v`.

Always back up your own chip before testing flash writes.
Your unit may differ from the MAME reference [firmware](firmware.md).
