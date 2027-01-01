; Generated from hwref/regs/vt_uart.toml by tools/hwref.py — do not edit.
; VT369 debug UART registers ($4198-$419D; TX on Port A bit 7).
; See docs/uart.md for baud dividers and live-hardware verification.

.ifndef __VT_UART_INC__
__VT_UART_INC__ = 1

.include "regs/vt_uart.inc"

; --- VT_UART_STAT ($4199) ---
VT_UART_TX_RDY = %00000010 ; TX FIFO ready for next byte

.endif
