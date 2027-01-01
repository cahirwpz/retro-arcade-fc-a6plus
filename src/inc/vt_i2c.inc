; Generated from hwref/regs/vt_i2c.toml by tools/hwref.py — do not edit.
; VT369 hardware I2C master registers ($4180-$4185, used for external 24C16).

.ifndef __VT_I2C_INC__
__VT_I2C_INC__ = 1

.include "regs/vt_i2c.inc"

; --- VT_I2C_STAT ($4185) ---
VT_I2C_NACK = %00000001 ; slave NACK observed
VT_I2C_DONE = %00000010 ; transfer complete

.endif
