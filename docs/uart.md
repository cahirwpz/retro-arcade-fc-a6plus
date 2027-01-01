# Debug UART

How to emit one-wire serial logs via the VT369 debug UART.
Register definitions live in [vt_uart.toml](../hwref/regs/vt_uart.toml).

## Logging from homebrew

Logging needs no display, so it works even when the LCD is blank or damaged:

1. Poll `VT_UART_STAT` until `VT_UART_TX_RDY` is set.
2. Write the outgoing byte to `VT_UART_TX`.

```asm
; Send byte in A over debug UART TX
uart_putc:
    pha
@wait:
    lda VT_UART_STAT
    and #VT_UART_TX_RDY
    beq @wait
    pla
    sta VT_UART_TX
    rts
```

Some board firmware configures UART TX before launching a ROM.
To initialize it yourself:

- Mux Port A bit 7 to UART TX (`VT_PINMUX_A |= $80`, `VT_GPIO_A_DIR |= $80`).
- Write `$88` (undecoded setup) to `VT_UART_STAT`, divider to `VT_UART_BAUD_LO`/`HI`, and `$00` to `VT_UART_CTRL`.

## Baud rate and clock

A6Plus ([R16]) and GB-50 ([R18]) dumps write `$7B` and `$05` to `VT_UART_BAUD_LO`/`HI`.
GB-50 ([R18]) prints its serial settings as `115200 8N1`.
Both the divider formula and the UART input clock are `unconfirmed` ([todo](todo.md)).

## Caveats

- Among studied dumps, only a VT389 (`rtvgc300`, [R21]) uses UART RX; VT369 RX support is unprobed.
- Live logic-analyzer confirmation of `115200 8N1` on Port A bit 7 remains [open](todo.md).

[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
