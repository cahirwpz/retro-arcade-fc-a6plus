; Generated from hwref/regs/vt_spi.toml by tools/hwref.py — do not edit.
; VT36x SPI XIP and SPI NOR flash controller register definitions.

.ifndef __VT_SPI_INC__
__VT_SPI_INC__ = 1

.include "regs/vt_spi.inc"

; --- VT_SPI_XIP_MODE ($4300) ---
VT_XIP_CMD_LOW  = $1E ; manual mode, CS# low; follows $2E before each opcode
VT_XIP_CMD_HIGH = $2E ; manual mode, CS# high; ends the previous command
VT_XIP_STD      = $26 ; standard XIP mode
VT_XIP_QUAD     = $2A ; quad SPI XIP mode

; --- VT_SPI_XIP_STAT ($4303) ---
VT_XIP_BUSY = %00000001 ; manual XIP SPI transfer busy

; --- VT_SPI_CTRL ($4350) ---
VT_SPI_CS_LOW   = $41 ; assert CS# (manual SPI mode)
VT_SPI_CS_HIGH  = $C1 ; deassert CS#
VT_SPI_DMA_MODE = $81 ; DMA program mode

; --- VT_SPI_RX ($4353) ---
VT_SPI_WIP = %00000001 ; $4353 bit 0: flash Write-In-Progress

; --- VT_SPI_STAT ($4354) ---
VT_SPI_BUSY = %00000001 ; $4354 bit 0: SPI byte transfer busy

; --- VT_SPI_DMA_TRIG ($4355) ---
VT_SPI_QPP_TRIG = $09 ; $4355 trigger: Quad Page Program (0x32)

.endif
