; Generated from hwref/memory.toml by tools/hwref.py — do not edit.
; VT369 address spaces as the main CPU and the PPU see them.

.ifndef __MEMORY_INC__
__MEMORY_INC__ = 1

; --- Main-CPU regions ---
VT_RAM               = $0000 ; 4 KiB internal RAM (the NES has the first 2 KiB)
VT_RAM_END           = $0FFF ; last byte of VT_RAM
VT_ONDIE_ROM         = $1000 ; 4 KiB on-die ROM (SPU and boot halves)
VT_ONDIE_ROM_END     = $1FFF ; last byte of VT_ONDIE_ROM
VT_SPU_ROM_IMAGE     = $1000 ; SPU ROM as the main CPU reads it
VT_SPU_ROM_IMAGE_END = $17FF ; last byte of VT_SPU_ROM_IMAGE
VT_BOOT_ROM          = $1800 ; main-CPU boot ROM
VT_BOOT_ROM_END      = $1FFF ; last byte of VT_BOOT_ROM
PPU_REGS             = $2000 ; RP2C02-compatible PPU registers
PPU_REGS_END         = $2007 ; last byte of PPU_REGS
VT_PPU_REGS          = $2008 ; extended PPU, CHR banking and LCDC
VT_PPU_REGS_END      = $207F ; last byte of VT_PPU_REGS
VT_SPU_PORTS         = $2100 ; main-CPU SPU port, role unknown
VT_SPU_PORTS_END     = $2103 ; last byte of VT_SPU_PORTS
VT_WIN_NTRAM         = $3000 ; direct window to PPU nametable RAM
VT_WIN_NTRAM_END     = $3FFF ; last byte of VT_WIN_NTRAM
APU_REGS             = $4000 ; RP2A03 APU, OAM DMA and pads
APU_REGS_END         = $401F ; last byte of APU_REGS
VT_DMA_REGS          = $4020 ; VT DMA; VT03 second APU removed
VT_DMA_REGS_END      = $403F ; last byte of VT_DMA_REGS
VT_SYS_REGS          = $4100 ; banking, CPU, math, GPIO, I2C, UART, ADC and serial
VT_SYS_REGS_END      = $41FF ; last byte of VT_SYS_REGS
VT_STORAGE_REGS      = $4200 ; SD/MMC and SPI NOR controllers
VT_STORAGE_REGS_END  = $43FF ; last byte of VT_STORAGE_REGS
VT_SPU_RAM           = $4800 ; 2 KiB RAM shared with the SPU
VT_SPU_RAM_END       = $4FFF ; last byte of VT_SPU_RAM
VT_WIN_CGRAM         = $5000 ; direct window to RGB555 palette RAM
VT_WIN_CGRAM_END     = $53FF ; last byte of VT_WIN_CGRAM
VT_WIN_CGRAM_BG      = $5000 ; 256 background colours
VT_WIN_CGRAM_BG_END  = $51FF ; last byte of VT_WIN_CGRAM_BG
VT_WIN_CGRAM_SPR     = $5200 ; 256 sprite colours
VT_WIN_CGRAM_SPR_END = $53FF ; last byte of VT_WIN_CGRAM_SPR
VT_WIN_OAM           = $5800 ; 512-byte OAM window, write-only
VT_WIN_OAM_END       = $59FF ; last byte of VT_WIN_OAM
VT_WRAM              = $6000 ; 8 KiB WRAM, or a ROM bank
VT_WRAM_END          = $7FFF ; last byte of VT_WRAM
PRG_ROM              = $8000 ; 4 x 8 KiB PRG ROM; MMC3 writes forward
PRG_ROM_END          = $FFFF ; last byte of PRG_ROM

; --- PPU regions ---
PPU_PATTERN          = $0000 ; pattern tables, planes 0-1 in all modes
PPU_PATTERN_END      = $1FFF ; last byte of PPU_PATTERN
PATTERN_0            = $0000 ; pattern table 0
PATTERN_0_END        = $0FFF ; last byte of PATTERN_0
PATTERN_1            = $1000 ; pattern table 1
PATTERN_1_END        = $1FFF ; last byte of PATTERN_1
PPU_NTRAM            = $2000 ; 2 KiB nametable RAM, selectable mirroring
PPU_NTRAM_END        = $2FFF ; last byte of PPU_NTRAM
NAMETABLE_0          = $2000 ; nametable 0
NAMETABLE_0_END      = $23FF ; last byte of NAMETABLE_0
NAMETABLE_1          = $2400 ; nametable 1
NAMETABLE_1_END      = $27FF ; last byte of NAMETABLE_1
NAMETABLE_2          = $2800 ; nametable 2
NAMETABLE_2_END      = $2BFF ; last byte of NAMETABLE_2
NAMETABLE_3          = $2C00 ; nametable 3
NAMETABLE_3_END      = $2FFF ; last byte of NAMETABLE_3
PPU_CGRAM            = $3C00 ; 512 RGB555 colours in extended modes
PPU_CGRAM_END        = $3FFF ; last byte of PPU_CGRAM
PPU_SPLIT_PAL_LO     = $3F00 ; split palette, low bytes
PPU_SPLIT_PAL_LO_END = $3F7F ; last byte of PPU_SPLIT_PAL_LO
PPU_PALETTE          = $3F00 ; 2bpp palettes; backdrop entries mirror
PPU_PALETTE_END      = $3F1F ; last byte of PPU_PALETTE
PALETTE_BG           = $3F00 ; 4 background palettes
PALETTE_BG_END       = $3F0F ; last byte of PALETTE_BG
PALETTE_SPR          = $3F10 ; 4 sprite palettes
PALETTE_SPR_END      = $3F1F ; last byte of PALETTE_SPR
PPU_SPLIT_PAL_HI     = $3F80 ; split palette, high bytes
PPU_SPLIT_PAL_HI_END = $3FFF ; last byte of PPU_SPLIT_PAL_HI
PPU_PATTERN_HI       = $4000 ; VT03 4bpp pattern planes 2-3
PPU_PATTERN_HI_END   = $5FFF ; last byte of PPU_PATTERN_HI

; --- SPU mailbox, main-CPU addresses ---
VT_SPU_VEC_IRQ    = $4FF8 ; slot for the SPU timer IRQ vector
VT_SPU_VEC_NMI    = $4FFA ; slot for the SPU NMI vector
VT_SPU_VEC_RESET  = $4FFC ; slot for the SPU RESET vector
VT_SPU_ROM_CH_PTR = $4860 ; 4 x 24-bit flash sample pointers (4-byte stride)
VT_SPU_ROM_BUSY   = $4867 ; 1 while the SPU IRQ handler runs
VT_SPU_ROM_TMR_LO = $486B ; negative 16-bit timer reload low
VT_SPU_ROM_TMR_HI = $486F ; negative 16-bit timer reload high
VT_SPU_ROM_PITCH  = $488A ; 4 x pitch: rate = timer * (pitch + 1) / 256
VT_SPU_ROM_TRIG   = $48A4 ; channel 0-3 trigger bitmask
VT_SPU_ROM_ACT    = $48A5 ; channel 0-3 active bitmask
VT_SPU_ROM_STOP   = $48A6 ; channel 0-3 stop bitmask
VT_SPU_ROM_CMD    = $48AB ; acts on change: $80 = first DSP byte + timer restart, else the rest
VT_SPU_ROM_MODE   = $48AC ; output mode ($00 mono; nonzero stereo)
VT_SPU_ROM_DSP    = $48AD ; 35-byte payload for the SPU_DSP_BASE block

; --- SPU ROM entry points, SPU addresses ---
VT_SPU_ROM_IRQ_ADPCM = $40AE ; VT_SPU_VEC_IRQ value: four ADPCM channels
VT_SPU_ROM_IRQ_SYNTH = $430D ; VT_SPU_VEC_IRQ value: four synth voices
VT_SPU_ROM_RESET     = $45E2 ; VT_SPU_VEC_RESET value
VT_SPU_ROM_NOP       = $45E0 ; VT_SPU_VEC_NMI value (NOP, RTI)

.endif
