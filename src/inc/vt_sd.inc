; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_SD_INC__
__VT_SD_INC__ = 1

; ===== hwref/regs/vt_sd.toml =====
; VT36x SD/MMC controller and SD Read/Write DMA register definitions.
; SD/MMC and Read/Write DMA ($4213, $4310-$4347) are live-verified on hardware.

; --- Registers ---
VT_SD_CLK_DIV   = $4213 ; SD/MMC clock prescaler ($81 init, $5A HS; observed on hw)
VT_SD_ARG0      = $4310 ; SD/MMC command argument byte 0 (observed on hw)
VT_SD_ARG1      = $4311 ; SD/MMC command argument byte 1 (observed on hw)
VT_SD_ARG2      = $4312 ; SD/MMC command argument byte 2 (observed on hw)
VT_SD_ARG3      = $4313 ; SD/MMC command argument byte 3; written last, so it likely starts the command (observed on hw)
VT_SD_CMD       = $4314 ; SD/MMC response type and checks (values observed on hw; bits match SDHCI)
VT_SD_CTRL      = $4315 ; SD/MMC command index, written before the argument (observed on hw)
VT_SD_STAT      = $4316 ; SD/MMC busy status (bit 0; observed on hw)
VT_SD_RESP0     = $4318 ; SD/MMC response byte 0 (observed on hw)
VT_SD_RESP1     = $4319 ; SD/MMC response byte 1 (observed on hw)
VT_SD_RESP2     = $431A ; SD/MMC response byte 2 (observed on hw)
VT_SD_RESP3     = $431B ; SD/MMC response byte 3 (observed on hw)
VT_SD_DMA_STAT  = $431C ; SD/MMC DMA done status/ack (bit 0 W1C; observed on hw)
VT_SD_431D      = $431D ; SD/MMC DMA status 431D (observed on hw)
VT_SD_BUS_WIDTH = $431E ; SD/MMC 4-bit/high-speed mode control (observed on hw)
VT_SD_MODE      = $431F ; SD/MMC clock/mode (bits 0-1; observed on hw)
VT_SD_RST_CTRL  = $4322 ; SD/MMC soft reset / transfer reset (1->0; observed on hw)
VT_SD_TMO_LO    = $4324 ; SD/MMC timeout/config low ($FF; observed on hw)
VT_SD_TMO_HI    = $4325 ; SD/MMC timeout/config high ($EF; observed on hw)
VT_SD_CMD_STAT  = $4326 ; SD/MMC command-done status (bit 0; observed on hw)
VT_SD_ERR_STAT  = $4327 ; SD/MMC command-error status (bit 7; observed on hw)
VT_SD_ERR_CODE  = $4328 ; SD/MMC error/timeout status (observed on hw)
VT_SD_WR_RAM_LO = $4330 ; SD write DMA CPU RAM source address low (observed on hw)
VT_SD_WR_RAM_HI = $4331 ; SD write DMA CPU RAM source address high (observed on hw)
VT_SD_WR_CFG0   = $4332 ; SD write DMA control byte 2 ($00; observed on hw)
VT_SD_WR_CFG1   = $4333 ; SD write DMA control byte 3 ($00; observed on hw)
VT_SD_WR_LBA0   = $4334 ; SD write DMA card block/byte address byte 0 (observed on hw)
VT_SD_WR_LBA1   = $4335 ; SD write DMA card block/byte address byte 1 (observed on hw)
VT_SD_WR_LBA2   = $4336 ; SD write DMA card block/byte address byte 2 (observed on hw)
VT_SD_WR_LBA3   = $4337 ; SD write DMA card block/byte address byte 3 / trigger (observed on hw)
VT_SD_RD_RAM_LO = $4340 ; SD read DMA CPU RAM destination address low (observed on hw)
VT_SD_RD_RAM_HI = $4341 ; SD read DMA CPU RAM destination address high (observed on hw)
VT_SD_RD_CFG0   = $4342 ; SD read DMA control byte 2 ($00; observed on hw)
VT_SD_RD_CFG1   = $4343 ; SD read DMA control byte 3 ($00; observed on hw)
VT_SD_RD_LBA0   = $4344 ; SD read DMA card block/byte address byte 0 (observed on hw)
VT_SD_RD_LBA1   = $4345 ; SD read DMA card block/byte address byte 1 (observed on hw)
VT_SD_RD_LBA2   = $4346 ; SD read DMA card block/byte address byte 2 (observed on hw)
VT_SD_RD_LBA3   = $4347 ; SD read DMA card block/byte address byte 3 / trigger (observed on hw)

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
