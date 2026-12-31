; VT02+/VT36x OneBus PRG banking, DMA, system control, I2C, and UART bits.
; ca65 header (address equates live in regs/vt_sys.inc, shared with da65).

.include "regs/vt_sys.inc"

; --- VT_DMA_CTRL ($4034) transfer mode & length (R3, R13) ---
VT_DMA_OAM       = %00000000    ; OAM DMA mode ($2004, paired with $4024/$4014)
VT_DMA_VRAM      = %00000001    ; bulk VRAM DMA mode ($2007)
VT_DMA_LEN_256   = %00000000    ; 256-byte transfer (bits 3-1 = 000)
VT_DMA_LEN_16    = %00001000    ; 16-byte transfer (bits 3-1 = 100)
VT_DMA_LEN_32    = %00001010    ; 32-byte transfer (bits 3-1 = 101)
VT_DMA_LEN_64    = %00001100    ; 64-byte transfer (bits 3-1 = 110)
VT_DMA_LEN_128   = %00001110    ; 128-byte transfer (bits 3-1 = 111)

; --- VT_DMA_EXT ($412D) values (observed in dump; bit roles unknown) ---
VT_DMA_EXT_VRAM  = $02          ; written by bank_3f before $4034/$4024 VRAM DMA
VT_DMA_EXT_OFF   = $00          ; written by the stock menu before a game launch

; --- VT_BANK_MODE ($4105) bits (R3, R13 unconfirmed) ---
VT_BANK_VDEC     = %10000000    ; Video Bank 0 alternate decode
VT_BANK_PDEC     = %01000000    ; Program Bank 0 alternate decode
VT_BANK_CHRRAM   = %00100000    ; use internal NTRAM as CHR-RAM

; --- VT_MIRROR ($4106) bits (R3, R13) ---
VT_MIRROR_V      = %00000000    ; vertical mirroring / horizontal scroll
VT_MIRROR_H      = %00000001    ; horizontal mirroring / vertical scroll
VT_MIRROR_1PAGE  = %00000010    ; single-screen mode (b0 picks page; R13 unconfirmed)

; --- VT_PRG_CTRL ($410B) bank window & control bits (R3, R13) ---
VT_PRG_512K      = %00000000    ; 512 KiB window (8 KiB banks via $4107-$410A)
VT_PRG_256K      = %00000001    ; 256 KiB window
VT_PRG_128K      = %00000010    ; 128 KiB window
VT_PRG_64K       = %00000011    ; 64 KiB window
VT_PRG_32K       = %00000100    ; 32 KiB window (MMC3 staging mode)
VT_PRG_16K       = %00000101    ; 16 KiB window
VT_PRG_XRWB      = %00001000    ; bit 3: 0=MMC3 write fwd on, 1=XRWB writes
VT_PRG_TRISTATE  = %00010000    ; bit 4: tri-state external bus
VT_PRG_RS232_EN  = %00100000    ; bit 5: legacy RS232 enable
VT_PRG_PQ2EN     = %01000000    ; bit 6: enable $4109 (PQ2) register
VT_PRG_IRQ_HSYNC = %10000000    ; bit 7: scanline IRQ clock (0=A12, 1=HSYNC)

; --- VT_REGION_STAT ($4119) read flags (observed in a6plus.rom/img; R1, R3, R13) ---
VT_REGION_PAL    = %00001000    ; bit 3 XPORN (0=NTSC, 1=PAL)
VT_REGION_50HZ   = %00010000    ; bit 4 XF5OR6 (0=60 Hz, 1=50 Hz)

; --- VT_CPU_CTRL ($411C) mode/clock/peripheral control bits (R1, R13) ---
VT_CPU_5MHZ      = %10000000    ; bit 7: 5.37 MHz CPU + new DMA (R1, R13; set on boot/SD)
VT_CPU_ROM6000   = %01000000    ; bit 6: map $4112 ROM at $6000-$7FFF (R1 unconfirmed)
VT_CPU_EXT2421   = %00100000    ; bit 5: EXT2421EN OA24-OA21 / ext I/O (R13)
VT_CPU_SLEEP     = %00001000    ; bit 3: whole-chip sleep mode (R13 unconfirmed)
VT_CPU_POWOFF    = %00000100    ; bit 2: power off (R13 unconfirmed)
VT_CPU_EXT_EN    = %00000001    ; bit 0: set in $A1/$21 on VT369 (IRQVS on VT18)
VT_CPU_FULL      = VT_CPU_5MHZ | VT_CPU_EXT2421 | VT_CPU_EXT_EN ; $A1
VT_CPU_NES       = VT_CPU_EXT2421 | VT_CPU_EXT_EN               ; $21

; --- VT_BOOT_STRAP ($412F) bits ---
VT_BOOT_BYPASS   = %00010000    ; bypass mask ROM init and jump straight to NOR

; --- VT_I2C_STAT ($4185) bits (hardware I2C master for external 24C16) ---
VT_I2C_NACK      = %00000001    ; slave NACK observed
VT_I2C_DONE      = %00000010    ; transfer complete

; --- VT_UART_STAT ($4199) bits ---
VT_UART_TX_RDY   = %00000010    ; TX FIFO ready for next byte
