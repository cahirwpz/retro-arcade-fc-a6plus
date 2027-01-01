; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_SERIAL_INC__
__VT_SERIAL_INC__ = 1

; ===== hwref/regs/vt_serial.toml =====
; VT369 serial TFT LCD transmitter ($4188-$418A) and legacy 3-wire LCD port ($4113-$412C).
; Roles come from R18-R23; the A6Plus firmware never uses them. See docs/peripherals.md.

; --- Registers ---
VT_SHIFT_FIRST = $4113 ; byte to send, MSB first; eight $4112 writes follow (R18, R21, R23, R26)
VT_LSER_4116   = $4116 ; written $00 before serial output (R18, R21-R23; role unknown)
VT_LSER_MODE   = $4118 ; port mode ($06 shift hardware, b1 clear for bit-banging; R18, R21-R23)
VT_LSER_4123   = $4123 ; written with $4121 before serial output (R18, R21-R23; role unknown)
VT_LGPIO_DIR   = $412B ; direction for $412C, 1 = output (R18, R21-R23)
VT_LGPIO_DATA  = $412C ; legacy port pins (R18, R21-R23)
VT_SER_CFG     = $4188 ; serial TFT LCD transmitter setup ($D0 then $9C/$92, or $9F/$97; R19, R21; bit roles unknown)
VT_SER_DATA    = $4189 ; transmit byte; sent as address, data pairs (R19, R21)
VT_SER_STAT    = $418A ; transmitter status (R19, R21)

; --- VT_LSER_MODE ($4118) ---
VT_LSER_SHIFT = %00000010 ; bit 1: send through $4113/$4112 instead of $412C pins

; --- VT_LGPIO_DATA ($412C) ---
VT_LGPIO_CS  = %00000001 ; bit 0: serial select, active low
VT_LGPIO_CLK = %00000100 ; bit 2: serial clock, rising edge
VT_LGPIO_SDA = %00001000 ; bit 3: serial data, MSB first
VT_LGPIO_IN5 = %00100000 ; bit 5: input, polled (R18, R22, R23)
VT_LGPIO_IN7 = %10000000 ; bit 7: input, polled (R18, R21)

; --- VT_SER_STAT ($418A) ---
VT_SER_READY = %00000100 ; bit 2: ready for the next byte

.endif
