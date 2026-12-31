; VT02+/VT36x OneBus PRG banking, DMA, system control, I2C, and UART bits.
; ca65 header (address equates live in regs/vt_sys.inc, shared with da65).

.include "regs/vt_sys.inc"

; --- VT_DMA_4034 ($4034) transfer mode ---
VT_DMA_OAM      = $00           ; OAM DMA mode (paired with $4024/$4014)
VT_DMA_VRAM     = $01           ; bulk VRAM DMA mode

; --- VT_PRG_SIZE ($410B) bank window modes (R3) ---
VT_PRG_512K     = $00           ; 512 KiB window (8 KiB banks via $4107-$410A)
VT_PRG_32K      = $04           ; 32 KiB window (MMC3 staging mode)
VT_PRG_16K      = $05           ; 16 KiB window

; --- VT_CTRL_411C ($411C) mode/peripheral unlock bits ---
VT_CTRL_WRAM_EN = %10000000     ; unlock $6000-$7FFF WRAM + SD DMA (observed)
VT_CTRL_EXT_IO  = %00100000     ; enable VT36x extended I/O ($41xx-$43xx)
VT_CTRL_EXT_EN  = %00000001     ; extended mode enable
VT_CTRL_FULL    = VT_CTRL_WRAM_EN | VT_CTRL_EXT_IO | VT_CTRL_EXT_EN ; $A1
VT_CTRL_NES     = VT_CTRL_EXT_IO | VT_CTRL_EXT_EN                   ; $21

; --- VT_BOOT_412F ($412F) bits ---
VT_BOOT_BYPASS  = %00010000     ; bypass mask ROM init and jump straight to NOR

; --- VT_I2C_STAT ($4185) bits (hardware I2C master for external 24C16) ---
VT_I2C_NACK     = %00000001     ; slave NACK observed
VT_I2C_DONE     = %00000010     ; transfer complete

; --- VT_UART_STAT ($4199) bits ---
VT_UART_TX_RDY  = %00000010     ; TX FIFO ready for next byte
