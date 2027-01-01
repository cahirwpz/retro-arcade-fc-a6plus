# Debug UART

How to emit one-wire serial logs via the VT369 debug UART.
Register definitions live in [vt_uart.toml](../hwref/regs/vt_uart.toml) (generating [vt_uart.inc](../src/inc/vt_uart.inc)).

## Logging from homebrew

Logging needs no display, so it works even when the LCD is blank or damaged:

1. Poll `VT_UART_STAT` until `VT_UART_TX_RDY` is set.
2. Write the outgoing byte to `VT_UART_TX`.

Some firmware sets up the UART before it launches your ROM.
To set it up yourself:

- Mux Port A bit 7 to UART TX (`VT_PINMUX_A |= $80`, `VT_GPIO_A_DIR |= $80`).
- Write `$88` to `VT_UART_STAT`, the 16-bit baud divider to `VT_UART_BAUD_LO`/`HI`, and `$00` to `VT_UART_CTRL`.

Among the dumps, only a VT389 (R21) receives data; VT369 RX support remains unprobed.

## Baud rate and clock

R16 and R18 write divider `$057B` (`1403`; `+1 = 1404`).
R18 then prints its settings as 115200 8N1.
That puts the clock at about 162 MHz (strong inference).

Live logic-analyzer verification on Port A bit 7 remains [open](todo.md).
