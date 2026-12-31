; VT36x SPI XIP, SD/MMC, SD Read/Write DMA, and SPI NOR bit definitions.
; ca65 header (address equates live in regs/vt_storage.inc, shared with da65).

.include "regs/vt_storage.inc"

; --- VT_PERIPH_4213 ($4213) SD/MMC clock prescaler values ---
VT_SD_CLK_INIT  = $81           ; slow init clock (~400 kHz)
VT_SD_CLK_HS    = $5A           ; high-speed data clock

; --- VT_SPI_XIP_MODE ($4300) & VT_SPI_XIP_STAT ($4303) ---
VT_XIP_STD      = $26           ; standard XIP mode
VT_XIP_QUAD     = $2A           ; quad SPI XIP mode
VT_XIP_BUSY     = %00000001     ; manual XIP SPI transfer busy

; --- SD/MMC controller status & control bits ($4316-$4327) ---
VT_SD_BUSY      = %00000001     ; $4316 bit 0: SD controller busy
VT_SD_DMA_DONE  = %00000001     ; $431C bit 0: SD read/write DMA complete (W1C)
VT_SD_4BIT_HS   = %00000001     ; $431E bit 0: 4-bit / high-speed bus enable
VT_SD_MODE_MASK = %00000011     ; $431F bits 0-1: SD clock/bus mode field
VT_SD_MODE_INIT = %00000001     ; $431F init mode
VT_SD_MODE_HS   = %00000010     ; $431F high-speed mode
VT_SD_RESET     = %00000001     ; $4322 bit 0: soft reset (write 1 then 0)
VT_SD_CMD_DONE  = %00000001     ; $4326 bit 0: command complete
VT_SD_CMD_ERR   = %10000000     ; $4327 bit 7: command/CRC/timeout error
VT_SD_OCR_CCS   = %01000000     ; ACMD41 R3 bit 30 (RESP3 bit 6): SDHC/SDXC CCS

; --- SPI NOR controller bits ($4350-$4355) ---
VT_SPI_CS_LOW   = $41           ; assert CS# (manual SPI mode)
VT_SPI_CS_HIGH  = $C1           ; deassert CS#
VT_SPI_DMA_MODE = $81           ; DMA program mode
VT_SPI_WIP      = %00000001     ; $4353 bit 0: flash Write-In-Progress
VT_SPI_BUSY     = %00000001     ; $4354 bit 0: SPI byte transfer busy
VT_SPI_QPP_TRIG = $09           ; $4355 trigger: Quad Page Program (0x32)
