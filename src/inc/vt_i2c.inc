; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_I2C_INC__
__VT_I2C_INC__ = 1

; ===== hwref/regs/vt_i2c.toml =====
; VT369 hardware I2C master registers ($4180-$4185, used for external 24C16).

; --- Registers ---
VT_I2C_ADDR   = $4180 ; hardware I2C slave address ($A1 = 24C16 read; observed in ROM)
VT_I2C_CTRL   = $4181 ; hardware I2C control ($01; observed in mask ROM)
VT_I2C_SUB_LO = $4182 ; hardware I2C byte offset low (observed in mask ROM)
VT_I2C_SUB_HI = $4183 ; hardware I2C byte offset high (observed in mask ROM)
VT_I2C_DATA   = $4184 ; hardware I2C trigger write / data read (observed in ROM)
VT_I2C_STAT   = $4185 ; hardware I2C status (bit 0 NACK, bit 1 done; observed in ROM)

; --- VT_I2C_STAT ($4185) ---
VT_I2C_NACK = %00000001 ; slave NACK observed
VT_I2C_DONE = %00000010 ; transfer complete

.endif
