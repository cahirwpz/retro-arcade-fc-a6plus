; Generated from hwref/regs/vt_serial.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT369 serial transmitter ($4188-$418A) and legacy 3-wire port ($4113-$412C).
; Roles come from R18-R23; the A6Plus firmware never uses them. See docs/peripherals.md.

VT_SHIFT_FIRST = $4113 ; byte to send, MSB first; eight $4112 writes follow (R18, R21, R23, R26)
VT_LSER_4116   = $4116 ; written $00 before serial output (R18, R21-R23; role unknown)
VT_LSER_MODE   = $4118 ; port mode ($06 shift hardware, b1 clear for bit-banging; R18, R21-R23)
VT_LSER_4123   = $4123 ; written with $4121 before serial output (R18, R21-R23; role unknown)
VT_LGPIO_DIR   = $412B ; direction for $412C, 1 = output (R18, R21-R23)
VT_LGPIO_DATA  = $412C ; legacy port pins (R18, R21-R23)
VT_SER_CFG     = $4188 ; transmitter setup ($D0 then $92, or $9F; R19, R21; bit roles unknown)
VT_SER_DATA    = $4189 ; transmit byte; sent as address, data pairs (R19, R21)
VT_SER_STAT    = $418A ; transmitter status (R19, R21)
