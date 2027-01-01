; Generated from hwref/regs/vt_sd.toml by tools/hwref.py — do not edit.
; VT36x SD/MMC controller and SD Read/Write DMA register definitions.
; SD/MMC and Read/Write DMA ($4213, $4310-$4347) are live-verified on hardware.

.ifndef __VT_SD_INC__
__VT_SD_INC__ = 1

.include "regs/vt_sd.inc"

; --- VT_SD_CLK_DIV ($4213) ---
VT_SD_CLK_INIT = $81 ; slow init clock (~400 kHz)
VT_SD_CLK_HS   = $5A ; high-speed data clock

; --- VT_SD_CMD ($4314) ---
; Bit roles are inferred from nine working init commands; bits 2 and 7-5 are unknown.
VT_SD_RESP_NONE   = %00000000 ; no response (CMD0)
VT_SD_RESP_136    = %00000001 ; 136-bit R2 (CMD2)
VT_SD_RESP_48     = %00000010 ; 48-bit R1/R3/R6/R7
VT_SD_RESP_MASK   = %00000011 ; bits 1-0: response length
VT_SD_CHECK_CRC   = %00001000 ; bit 3: check the response CRC (clear for ACMD41)
VT_SD_CHECK_INDEX = %00010000 ; bit 4: check the response command index

; --- VT_SD_STAT ($4316) ---
VT_SD_BUSY = %00000001 ; $4316 bit 0: SD controller busy

; --- VT_SD_RESP3 ($431B) ---
VT_SD_OCR_CCS = %01000000 ; ACMD41 R3 bit 30 (RESP3 bit 6): SDHC/SDXC CCS

; --- VT_SD_DMA_STAT ($431C) ---
VT_SD_DMA_DONE = %00000001 ; $431C bit 0: SD read/write DMA complete (W1C)

; --- VT_SD_BUS_WIDTH ($431E) ---
VT_SD_4BIT_HS = %00000001 ; $431E bit 0: 4-bit / high-speed bus enable

; --- VT_SD_MODE ($431F) ---
VT_SD_MODE_INIT = %00000001 ; $431F init mode
VT_SD_MODE_HS   = %00000010 ; $431F high-speed mode
VT_SD_MODE_MASK = %00000011 ; $431F bits 0-1: SD clock/bus mode field

; --- VT_SD_RST_CTRL ($4322) ---
VT_SD_RESET = %00000001 ; $4322 bit 0: soft reset (write 1 then 0)

; --- VT_SD_CMD_STAT ($4326) ---
VT_SD_CMD_DONE = %00000001 ; $4326 bit 0: command complete

; --- VT_SD_ERR_STAT ($4327) ---
VT_SD_CMD_ERR = %10000000 ; $4327 bit 7: command/CRC/timeout error

.endif
