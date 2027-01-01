; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_SPI_INC__
__VT_SPI_INC__ = 1

; ===== hwref/regs/vt_spi.toml =====
; VT36x SPI XIP and SPI NOR flash controller register definitions.

; --- Registers ---
VT_SPI_CLK_DIV    = $4214 ; SPI flash write unlock/clock ($7A before erase; observed in dump)
VT_SPI_XIP_MODE   = $4300 ; SPI XIP mode ($26/$2A XIP, $2D/$2E/$1E manual; observed in ROM)
VT_SPI_XIP_TX     = $4301 ; SPI XIP manual TX opcode/data byte (observed in mask ROM)
VT_SPI_XIP_RX     = $4302 ; SPI XIP manual RX: any write clocks a byte in, then read it (observed in mask ROM)
VT_SPI_XIP_STAT   = $4303 ; SPI XIP busy status (bit 0 polled; observed in mask ROM)
VT_SYS_4304       = $4304 ; SPI/boot control 4304 ($01 on boot; observed in dump)
VT_SPI_XIP_TRIG   = $4305 ; SPI XIP reload trigger ($01/$11; observed in mask ROM)
VT_SPI_XIP_ADDR0  = $4306 ; XIP start address low ($00; mask ROM, inferred)
VT_SPI_XIP_ADDR1  = $4307 ; XIP start address mid ($00; mask ROM, inferred)
VT_SPI_XIP_ADDR2  = $4308 ; XIP start address high ($00; mask ROM, inferred)
VT_SPI_XIP_4309   = $4309 ; $00 then $01, each followed by $4305 = $11 (mask ROM; role unknown)
VT_SPI_CTRL       = $4350 ; SPI NOR CS/mode ($41 assert, $C1 deassert, $81 DMA; dump)
VT_SPI_TX         = $4352 ; SPI NOR TX opcode/byte (06/D8/20/60/05/32; dump)
VT_SPI_RX         = $4353 ; SPI NOR RX byte / RDSR readback (bit 0 WIP; dump)
VT_SPI_STAT       = $4354 ; SPI NOR transfer busy flag (bit 0 polled; dump)
VT_SPI_DMA_TRIG   = $4355 ; SPI NOR DMA trigger ($09 = Quad Page Program; dump)
VT_SPI_DMA_ADDR0  = $4356 ; SPI NOR DMA 24-bit flash address low (dump)
VT_SPI_DMA_ADDR1  = $4357 ; SPI NOR DMA 24-bit flash address mid (dump)
VT_SPI_DMA_ADDR2  = $4358 ; SPI NOR DMA 24-bit flash address high (dump)
VT_SPI_BUS_MODE   = $4359 ; SPI NOR mode/bus width ($21 1-bit, $20/$22 quad; dump)
VT_SPI_DMA_LEN_LO = $435C ; SPI NOR DMA length low ($00; dump)
VT_SPI_DMA_LEN_HI = $435D ; SPI NOR DMA length high ($01 = 256-byte page; dump)
VT_SPI_DMA_RAM_LO = $435E ; SPI NOR DMA CPU RAM source address low (dump)
VT_SPI_DMA_RAM_HI = $435F ; SPI NOR DMA CPU RAM source address high (dump)
VT_SYS_4360       = $4360 ; SPI/boot control 4360 ($01 on menu boot; dump)
VT_SPI_WR_EN      = $4363 ; SPI/flash write-enable mode bit 0 (dump)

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
