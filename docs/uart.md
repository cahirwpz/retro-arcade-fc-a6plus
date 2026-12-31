# Debug UART

How to emit one-wire serial logs via VT369 TX-only UART, and what stock firmware prints.
Addresses live in [regs/vt_sys.inc](../src/inc/regs/vt_sys.inc); status bits live in [vt_sys.inc](../src/inc/vt_sys.inc).
For physical board de-bricking, see [recovery](recovery.md).

## Logging from homebrew

The loader already configures UART TX on GPIO Port A bit 7 before launch ([init](init.md)).
Homebrew can log bytes immediately—even when the LCD panel is blank or damaged:

1. Poll `VT_UART_STAT` (`$4199`) until `VT_UART_TX_RDY` (bit 1) is set.
2. Write the outgoing byte to `VT_UART_TX` (`$419D`).

To re-initialize the peripheral yourself (as in `bank_3e:uart_init`):

- Mux Port A bit 7 to UART TX (`VT_PINMUX_A |= $80`, `VT_GPIO_A_DIR |= $80`).
- Write `$88` to `VT_UART_STAT`, the 16-bit baud divider to `VT_UART_BAUD_LO`/`HI`, and `$00` to `VT_UART_CTRL`.

No mapped firmware routine reads UART RX or offers an interactive monitor.

## Baud rate and clock

Stock firmware loads divider `$057B` (`1403`; `+1 = 1404`), which matches the 27 MHz clock family within 0.2%.
Candidate rates: **9600** (13.5 MHz), **19200** (27 MHz), **38400** (54 MHz) or **115200** (162 MHz).
Exact baud rate and crystal frequency await logic-analyzer measurement on live hardware ([todo](todo.md)).

## Stock loader telemetry

Reference disassembly shows what the A6Plus loader emits during boot and flashing:

- **Boot and FAT (`bank_3f:cc65_printf`):** `\r\n`, one dot per SD `ACMD41` retry and FAT16/32 sector metrics.
- **SPI erase (`ram_6000:ram_uart_putc`):** `'6'` (iNES), `'0'` (`SDSYSTEM.BIN`), `'1'` (raw) and `'2'` (done).
- **SPI write and launch:** `'8'` (iNES), `'3'` (raw), `'4'` (page pair done) and `'5'` (`launch_alt`).
- **Unused helper (`bank_3e:uart_hexdump`):** Dead code dumps 256 bytes of `$7A00` in uppercase hex.
