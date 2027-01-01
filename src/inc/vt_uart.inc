; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_UART_INC__
__VT_UART_INC__ = 1

; ===== hwref/regs/vt_uart.toml =====
; VT369 debug UART registers ($4198-$419D; TX on Port A bit 7).
; See docs/uart.md for baud dividers and live-hardware verification.

; --- Registers ---
VT_UART_CTRL    = $4198 ; VT369 debug UART control ($00 on init; VT268-like, R1)
VT_UART_STAT    = $4199 ; UART status (R: bit 1 TX ready), setup (W: $88; R1, R16)
VT_UART_BAUD_LO = $419A ; VT369 debug UART 16-bit baud divider low ($7B; dump)
VT_UART_BAUD_HI = $419B ; VT369 debug UART 16-bit baud divider high ($05; dump)
VT_UART_TX      = $419D ; VT369 debug UART TX data port (Port A bit 7; dump, R1)

; --- VT_UART_STAT ($4199) ---
VT_UART_TX_RDY = %00000010 ; TX FIFO ready for next byte

.endif
