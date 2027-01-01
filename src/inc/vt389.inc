; Generated from hwref/regs/vt389.toml by tools/hwref.py — do not edit.
; Registers seen only on a VT389 board (R21); not known to exist on a VT369.
; See docs/boards/rtvgc300/hardware.md for how they fit together.

.ifndef __VT389_INC__
__VT389_INC__ = 1

.include "regs/vt389.inc"

; --- VT389_KEY_STAT ($415C) ---
VT389_KEY_POWER  = %00000001 ; bit 0: power key
VT389_KEY_VOLUME = %00010000 ; bit 4: volume key candidate

; --- VT389_UART_RX_CTRL ($41A0) ---
VT389_UART_RX_RESET = %10000000 ; bit 7: set, then cleared, after setup

.endif
