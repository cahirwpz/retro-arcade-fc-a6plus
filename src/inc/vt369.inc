; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT369_INC__
__VT369_INC__ = 1

.include "regs/cpu_all.inc"

; --- Registers that overlap PRG ROM ---
MMC3_BANK_SEL   = $8000 ; bank register select (b2-0) + PRG/CHR mode
MMC3_BANK_DATA  = $8001 ; bank register data for selected slot
MMC3_MIRROR     = $A000 ; nametable mirroring (0=vertical, 1=horizontal)
MMC3_WRAM_CTRL  = $A001 ; PRG RAM enable and write protect
MMC3_IRQ_LATCH  = $C000 ; scanline IRQ counter reload value
MMC3_IRQ_RELOAD = $C001 ; scanline IRQ counter reload trigger
MMC3_IRQ_DIS    = $E000 ; scanline IRQ disable and acknowledge
MMC3_IRQ_EN     = $E001 ; scanline IRQ enable

; ===== hwref/regs/apu.toml =====
; Standard NES 2A03 APU and controller register addresses and bit definitions.

; --- APU_SQ1_VOL ($4000), APU_SQ2_VOL ($4004), APU_NOISE_VOL ($400C) bits ---
SQ_DUTY_12   = %00000000 ; pulse duty: 12.5%
SQ_DUTY_25   = %01000000 ; pulse duty: 25%
SQ_DUTY_50   = %10000000 ; pulse duty: 50%
SQ_DUTY_75   = %11000000 ; pulse duty: 75% (25% inverted)
SQ_DUTY_MASK = %11000000 ; pulse duty field (bits 7-6)
VOL_HALT     = %00100000 ; envelope loop / length counter halt
VOL_CONSTANT = %00010000 ; constant volume (0 = envelope decay)
VOL_MASK     = %00001111 ; volume / envelope period (bits 3-0)

; --- APU_SQ1_SWEEP ($4001), APU_SQ2_SWEEP ($4005) bits ---
SWEEP_ON          = %10000000 ; enable frequency sweep
SWEEP_PERIOD_MASK = %01110000 ; divider period (bits 6-4)
SWEEP_NEGATE      = %00001000 ; negate sweep (pitch up)
SWEEP_SHIFT_MASK  = %00000111 ; shift count (bits 2-0)

; --- APU_*_HI ($4003, $4007, $400B, $400F) bits ---
LEN_INDEX_MASK = %11111000 ; length counter table index (bits 7-3)
TIMER_HI_MASK  = %00000111 ; timer high bits 10-8 (bits 2-0)

; --- APU_TRI_LINEAR ($4008) ---
TRI_HALT        = %10000000 ; length counter halt / linear counter control
TRI_LINEAR_MASK = %01111111 ; linear counter reload value (bits 6-0)

; --- APU_NOISE_LO ($400E) ---
NOISE_PERIODIC    = %10000000 ; short 93-step periodic noise mode
NOISE_PERIOD_MASK = %00001111 ; noise period table index (bits 3-0)

; --- APU_DMC_FREQ ($4010) ---
DMC_IRQ       = %10000000 ; assert IRQ when sample completes
DMC_LOOP      = %01000000 ; loop sample playback
DMC_RATE_MASK = %00001111 ; DMC rate table index (bits 3-0)

; --- APU_DMC_RAW ($4011) ---
DMC_RAW_MASK = %01111111 ; 7-bit DAC direct load (bits 6-0)

; --- APU_STATUS ($4015) ---
APU_DMC_IRQ   = %10000000 ; R: DMC IRQ flag active
APU_FRAME_IRQ = %01000000 ; R: frame counter IRQ active (cleared on read)
APU_EN_DMC    = %00010000 ; RW: DMC channel enable / active
APU_EN_NOISE  = %00001000 ; RW: noise channel enable / active
APU_EN_TRI    = %00000100 ; RW: triangle channel enable / active
APU_EN_SQ2    = %00000010 ; RW: pulse 2 channel enable / active
APU_EN_SQ1    = %00000001 ; RW: pulse 1 channel enable / active

; --- JOY2_FRAME ($4017) ---
FRAME_5STEP   = %10000000 ; 5-step APU frame sequencer
FRAME_IRQ_OFF = %01000000 ; inhibit APU frame IRQ

; --- JOY1 ($4016) / JOY2 ($4017) strobe, serial bit, and shifted buttons ---
JOY_STROBE    = %00000001 ; W ($4016): latch shift registers
JOY_DATA_BIT  = %00000001 ; R ($4016/$4017): next serial button bit
BUTTON_A      = %10000000
BUTTON_B      = %01000000
BUTTON_SELECT = %00100000
BUTTON_START  = %00010000
BUTTON_UP     = %00001000
BUTTON_DOWN   = %00000100
BUTTON_LEFT   = %00000010
BUTTON_RIGHT  = %00000001

; ===== hwref/regs/mmc3.toml =====
; MMC3 (NES mapper 4) compatibility write ports and bit definitions (R10).
; Not in src/inc/regs/ because $8000-$FFFF overlap PRG ROM in da65.
; On VT02+/VT369, writes forward to $4101-$4108 and $2012-$2017 when
; VT_PRG_CTRL bit 3 = 0, except $A001, which has no effect there (R14).

; --- MMC3_BANK_SEL ($8000) ---
MMC3_CHR_INV  = %10000000 ; swap 2x2K / 4x1K CHR regions ($0000 <-> $1000)
MMC3_PRG_SWAP = %01000000 ; swap $8000 and $C000 PRG slots (R6 <-> -2)
MMC3_REG_CHR0 = %00000000 ; R0: 2 KiB CHR bank at $0000 (or $1000)
MMC3_REG_CHR1 = %00000001 ; R1: 2 KiB CHR bank at $0800 (or $1800)
MMC3_REG_CHR2 = %00000010 ; R2: 1 KiB CHR bank at $1000 (or $0000)
MMC3_REG_CHR3 = %00000011 ; R3: 1 KiB CHR bank at $1400 (or $0400)
MMC3_REG_CHR4 = %00000100 ; R4: 1 KiB CHR bank at $1800 (or $0800)
MMC3_REG_CHR5 = %00000101 ; R5: 1 KiB CHR bank at $1C00 (or $0C00)
MMC3_REG_PRG0 = %00000110 ; R6: 8 KiB PRG bank at $8000 (or $C000)
MMC3_REG_PRG1 = %00000111 ; R7: 8 KiB PRG bank at $A000

; --- MMC3_MIRROR ($A000) ---
MMC3_MIRROR_V = %00000000 ; vertical mirroring
MMC3_MIRROR_H = %00000001 ; horizontal mirroring

; --- MMC3_WRAM_CTRL ($A001) ---
MMC3_WRAM_EN = %10000000 ; enable $6000-$7FFF WRAM
MMC3_WRAM_RO = %01000000 ; write-protect $6000-$7FFF WRAM

; ===== hwref/regs/ppu.toml =====
; Standard NES 2C02 PPU register addresses, bits, PPU memory map, and OAM constants.

; --- PPUCTRL ($2000) ---
CTRL_NMI      = %10000000 ; NMI at start of vblank
CTRL_EXT_OUT  = %01000000 ; PPU master/slave select
CTRL_SPR_8X16 = %00100000 ; 8x16 sprites (0 = 8x8)
CTRL_BG_1000  = %00010000 ; background pattern table at $1000
CTRL_SPR_1000 = %00001000 ; sprite pattern table at $1000
CTRL_INC_32   = %00000100 ; PPUDATA step +32 down (0 = +1 across)
CTRL_NT_2000  = %00000000 ; base nametable $2000
CTRL_NT_2400  = %00000001 ; base nametable $2400
CTRL_NT_2800  = %00000010 ; base nametable $2800
CTRL_NT_2C00  = %00000011 ; base nametable $2C00
CTRL_NT_MASK  = %00000011 ; base nametable bits 1-0

; --- PPUMASK ($2001) ---
MASK_EMPH_B   = %10000000                     ; emphasize blue
MASK_EMPH_G   = %01000000                     ; emphasize green (red on PAL 2C07)
MASK_EMPH_R   = %00100000                     ; emphasize red (green on PAL 2C07)
MASK_SHOW_SPR = %00010000                     ; show sprites
MASK_SHOW_BG  = %00001000                     ; show background
MASK_SPR_LEFT = %00000100                     ; show sprites in leftmost 8 pixels
MASK_BG_LEFT  = %00000010                     ; show background in leftmost 8 pixels
MASK_GREY     = %00000001                     ; greyscale
MASK_BG       = MASK_SHOW_BG | MASK_BG_LEFT
MASK_SPR      = MASK_SHOW_SPR | MASK_SPR_LEFT

; --- PPUSTATUS ($2002) ---
STATUS_VBLANK   = %10000000 ; vblank active (cleared on read)
STATUS_SPR0     = %01000000 ; sprite 0 hit
STATUS_OVERFLOW = %00100000 ; sprite overflow

; --- PPU table sizes (addresses: memory.toml) ---
PATTERN_SIZE   = $1000               ; 4 KiB per pattern table
TILE_SIZE      = 8                   ; pixels per tile side
NAMETABLE_SIZE = $0400               ; 960 tiles + 64 attribute bytes
ATTRIBUTES     = $03C0               ; attribute table offset from nametable base
ATTR_TILES     = 4                   ; tiles an attribute byte covers each way
NT_COLUMNS     = 32                  ; tiles per nametable row
NT_ROWS        = 30                  ; tile rows per nametable
PICTURE_LINES  = NT_ROWS * TILE_SIZE ; visible scanlines (240)

; --- 2C02 palette byte fields: luma (bits 5-4) | hue (bits 3-0) ---
COLOR_BLACK    = $0F ; canonical black ($0D upsets some TVs)
LUMA_DARK      = $00
LUMA_MEDIUM    = $10
LUMA_LIGHT     = $20
LUMA_PALE      = $30
HUE_GRAY       = $00
HUE_AZURE      = $01
HUE_BLUE       = $02
HUE_VIOLET     = $03
HUE_MAGENTA    = $04
HUE_ROSE       = $05
HUE_RED        = $06
HUE_ORANGE     = $07
HUE_YELLOW     = $08
HUE_CHARTREUSE = $09
HUE_GREEN      = $0A
HUE_SPRING     = $0B
HUE_CYAN       = $0C

; --- $2006/$2005/$2005/$2006 split-scroll bit shifts & masks ---
SCROLL_NT_SHIFT = 2
SCROLL_NT_2000  = 0 << SCROLL_NT_SHIFT
SCROLL_NT_2400  = 1 << SCROLL_NT_SHIFT
SCROLL_NT_2800  = 2 << SCROLL_NT_SHIFT
SCROLL_NT_2C00  = 3 << SCROLL_NT_SHIFT
SCROLL_Y_COARSE = %11111000
SCROLL_Y_SHIFT  = 2
SCROLL_X_MASK   = $FF
SCROLL_X_SHIFT  = 3

; --- OAM entry layout & attribute bits (64 sprites x 4 bytes) ---
OAM_Y          = 0         ; Y position minus 1
OAM_TILE       = 1         ; tile index (bit 0 picks table in 8x16 mode)
OAM_ATTR       = 2         ; attributes (flip, priority, palette bits 1-0)
OAM_X          = 3         ; X position
OAM_SIZE       = 4         ; bytes per OAM sprite entry
OAM_HIDE       = $FF       ; Y >= $EF hides sprite below picture
SPR_FLIP_V     = %10000000 ; flip sprite vertically
SPR_FLIP_H     = %01000000 ; flip sprite horizontally
SPR_BEHIND     = %00100000 ; draw sprite behind background
SPR_PAL_MASK   = %00000011 ; sprite palette bits 1-0
TILE_8X16_1000 = %00000001 ; OAM_TILE bit 0: select $1000 in 8x16 mode

; ===== hwref/regs/vt389.toml =====
; Registers seen only on a VT389 board (R21); not known to exist on a VT369.
; See docs/boards/rtvgc300/hardware.md for how they fit together.

; --- VT389_KEY_STAT ($415C) ---
VT389_KEY_POWER  = %00000001 ; bit 0: power key
VT389_KEY_VOLUME = %00010000 ; bit 4: volume key candidate

; --- VT389_UART_RX_CTRL ($41A0) ---
VT389_UART_RX_RESET = %10000000 ; bit 7: set, then cleared, after setup

; ===== hwref/regs/vt_adc.toml =====
; VT369 analog-to-digital converter ($41B0-$41B9).
; Roles come from R19 and R21; the A6Plus firmware never uses it. See docs/peripherals.md.

; --- VT_ADC_CTRL ($41B7) ---
VT_ADC_EN    = %00000001 ; bit 0: enable, written first
VT_ADC_START = %00000100 ; bit 2: W start, R conversion done

; ===== hwref/regs/vt_alu.toml =====
; VT369 memory-mapped 16x16 multiplier and 32/16 divider registers ($4130-$4138).
; See docs/cpu.md for operand layouts and live-hardware verification.

; ===== hwref/regs/vt_banking.toml =====
; VT02+/VT36x OneBus PRG banking, scanline IRQ, mirroring, and outer-base definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- VT_BANK_MODE ($4105) ---
; Forwarded from MMC3 $8000 when VT_PRG_CTRL bit 3 = 0.
VT_BANK_VDEC     = %10000000 ; COMR7: swap CHR $0000 and $1000 halves
VT_BANK_PDEC     = %01000000 ; COMR6: swap the $8000 and $C000 PRG slots
VT_BANK_CHRRAM   = %00100000 ; use internal NTRAM as CHR-RAM (R3, R13 unconfirmed)
VT_BANK_PTR_MASK = %00000111 ; register that MMC3 $8001 writes go to

; --- VT_MIRROR ($4106) ---
VT_MIRROR_V     = %00000000 ; vertical mirroring / horizontal scroll
VT_MIRROR_H     = %00000001 ; horizontal mirroring / vertical scroll
VT_MIRROR_1PAGE = %00000010 ; single-screen mode (b0 picks page in R13; page 0 in R14)

; --- VT_PRG_CTRL ($410B) ---
VT_PRG_512K      = %00000000 ; 512 KiB window (8 KiB banks via $4107-$410A)
VT_PRG_256K      = %00000001 ; 256 KiB window
VT_PRG_128K      = %00000010 ; 128 KiB window
VT_PRG_64K       = %00000011 ; 64 KiB window
VT_PRG_32K       = %00000100 ; 32 KiB window (MMC3 staging mode)
VT_PRG_16K       = %00000101 ; 16 KiB window
VT_PRG_8K        = %00000110 ; 8 KiB window (R14)
VT_PRG_2M        = %00000111 ; 2 MiB window (R14)
VT_PRG_XRWB      = %00001000 ; bit 3: 0=MMC3 write fwd on, 1=XRWB writes (1 for $6000 ROM in R19-R22)
VT_PRG_TRISTATE  = %00010000 ; bit 4: tri-state external bus
VT_PRG_RS232_EN  = %00100000 ; bit 5: legacy RS232 enable
VT_PRG_PQ2EN     = %01000000 ; bit 6: enable $4109 (PQ2) register
VT_PRG_IRQ_HSYNC = %10000000 ; bit 7: scanline IRQ clock (0=A12, 1=HSYNC)

; --- VT_MAPPER_CTRL ($411D) ---
VT_MAPPER_CHRRAM = %00000100 ; bit 2: CHR-RAM instead of CHR-ROM

; ===== hwref/regs/vt_dma.toml =====
; VT02+/VT36x extended OAM and bulk VRAM DMA register definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- VT_DMA_CTRL ($4034) ---
; VRAM DMA writes from the last $2006 address and steps it by 1 or 32 (PPUCTRL b2).
; Later $4014 writes continue at the next VRAM or OAM address (R19-R21).
VT_DMA_OAM      = %00000000 ; OAM DMA mode ($2004, paired with $4024/$4014)
VT_DMA_VRAM     = %00000001 ; bulk VRAM DMA mode ($2007)
VT_DMA_LEN_256  = %00000000 ; 256-byte transfer (bits 3-1 = 000)
VT_DMA_LEN_2    = %00000010 ; 2-byte transfer (bits 3-1 = 001; R14)
VT_DMA_LEN_4    = %00000100 ; 4-byte transfer (bits 3-1 = 010; R14)
VT_DMA_LEN_8    = %00000110 ; 8-byte transfer (bits 3-1 = 011; R14)
VT_DMA_LEN_16   = %00001000 ; 16-byte transfer (bits 3-1 = 100)
VT_DMA_LEN_32   = %00001010 ; 32-byte transfer (bits 3-1 = 101)
VT_DMA_LEN_64   = %00001100 ; 64-byte transfer (bits 3-1 = 110)
VT_DMA_LEN_128  = %00001110 ; 128-byte transfer (bits 3-1 = 111)
VT_DMA_SRC_MASK = %11110000 ; bits 7-4: source address bits 7-4 (bank_3f, R1, R14)

; --- VT_DMA_EXT ($412D) ---
; R19-R21 set $03 for VRAM and OAM DMA. R16 and R18 set $02 for VRAM DMA only.
VT_DMA_EXT_VRAM = $02 ; written by bank_3f before $4034/$4024 VRAM DMA
VT_DMA_EXT_GAME = $03 ; set once for VRAM and OAM DMA (R19-R21)
VT_DMA_EXT_OFF  = $00 ; written by the stock menu before a game launch

; ===== hwref/regs/vt_gpio.toml =====
; VT36x GPIO Ports A-F and pin-mux register addresses and bit definitions.
; Every port has the same four registers (R14; matches the dump and live I2C):
;   +0 DIR   1 = output
;   +1 PULL  pull/mode control
;   +2 LATCH output latch, read back as written; never shows an input level
;   +3 PIN   R: pin level on inputs, latch on outputs; W: changes output bits only
; Ports P0 ($4140, mux $4154) and P5 ($41E0, mux $4159) have no A6Plus use (R14, R18-R23).
; Logical LCD assignments live in docs/boards/a6plus/panel.md.

; --- Port A ($4144/$4147) LCD 8080 control signals (docs/boards/a6plus/panel.md) ---
VT_LCD_RESET = %00000010 ; bit 1: LCD RESET#
VT_LCD_D15   = %00010000 ; bit 4: LCD D15
VT_LCD_WR    = %00100000 ; bit 5: LCD WR#
VT_LCD_CS    = %01000000 ; bit 6: LCD CS#

; --- Port B ($4148/$414B/$4156) LCD D/C, TF slot SD/I2C, and anti-clone I2C ---
VT_LCD_DC     = %00000010                     ; bit 1: LCD D/C
VT_PB_I2C_HW  = %00001100                     ; bits 2-3: TF-slot hardware I2C ($4180-$4185)
VT_PB_SD_MASK = %00111100                     ; bits 2-5: TF-slot SD/MMC signals
VT_PB_I2C_SDA = %01000000                     ; bit 6: bit-banged I2C $E0/$E1 SDA
VT_PB_I2C_SCL = %10000000                     ; bit 7: bit-banged I2C $E0/$E1 SCL
VT_PB_I2C_SW  = VT_PB_I2C_SCL | VT_PB_I2C_SDA ; bits 6-7

; --- Port F ($41E8/$41EB/$415B) TF-slot SD/MMC signals ---
VT_PF_SD_MASK = %00110000 ; bits 4-5: TF-slot SD/MMC signals

; --- VT_GPIO_D_PIN ($4153) ---
VT_PD_AV_DET = %00000001 ; bit 0: analog AV-out jack detect

; --- VT_PERIPH_MUX ($415E) ---
VT_MUX_I2C_HW = %00000001 ; bit 0: route Port B bits 2-3 to hardware I2C
VT_MUX_DMA_EN = %00000100 ; bit 2: enable SD/WRAM DMA path (observed)
VT_MUX_SD_EN  = %00010000 ; bit 4: route TF pins to SD/MMC controller
VT_MUX_BIT6   = %01000000 ; bit 6: cleared during bit-banged I2C $E0/$E1

; ===== hwref/regs/vt_i2c.toml =====
; VT369 hardware I2C master registers ($4180-$4185, used for external 24C16).

; --- VT_I2C_STAT ($4185) ---
VT_I2C_NACK = %00000001 ; slave NACK observed
VT_I2C_DONE = %00000010 ; transfer complete

; ===== hwref/regs/vt_lcdc.toml =====
; VT369 LCD controller (LCDC) geometry, scaling, and timing registers ($2040-$2049).
; See docs/boards/a6plus/panel.md for active board panel timings.

; ===== hwref/regs/vt_sd.toml =====
; VT36x SD/MMC controller and SD Read/Write DMA register definitions.
; SD/MMC and Read/Write DMA ($4213, $4310-$4347) are live-verified on hardware.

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

; ===== hwref/regs/vt_serial.toml =====
; VT369 serial transmitter ($4188-$418A) and legacy 3-wire port ($4113-$412C).
; Roles come from R18-R23; the A6Plus firmware never uses them. See docs/peripherals.md.

; --- VT_LSER_MODE ($4118) ---
VT_LSER_SHIFT = %00000010 ; bit 1: send through $4113/$4112 instead of $412C pins

; --- VT_LGPIO_DATA ($412C) ---
VT_LGPIO_CS  = %00000001 ; bit 0: serial select, active low
VT_LGPIO_CLK = %00000100 ; bit 2: serial clock, rising edge
VT_LGPIO_SDA = %00001000 ; bit 3: serial data, MSB first
VT_LGPIO_IN5 = %00100000 ; bit 5: input, polled (R18, R22, R23)
VT_LGPIO_IN7 = %10000000 ; bit 7: input, polled (R18, R21)

; --- VT_SER_STAT ($418A) ---
VT_SER_READY = %00000100 ; bit 2: ready for the next byte

; ===== hwref/regs/vt_spi.toml =====
; VT36x SPI XIP and SPI NOR flash controller register definitions.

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

; ===== hwref/regs/vt_sys.toml =====
; VT36x CPU clock/mode, region, AV/backlight, OTP/trim, boot strap, and SPU reset.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- VT_REGION_STAT ($4119) ---
VT_REGION_PAL  = %00001000 ; bit 3 XPORN (0=NTSC, 1=PAL)
VT_REGION_50HZ = %00010000 ; bit 4 XF5OR6 (0=60 Hz, 1=50 Hz)

; --- VT_CPU_CTRL ($411C) ---
VT_CPU_5MHZ    = %10000000                                    ; bit 7: 5.37 MHz CPU (3x on the console) + new DMA (R1, R13; set on boot/SD)
VT_CPU_ROM6000 = %01000000                                    ; bit 6: map $4112 ROM at $6000-$7FFF (R1, R14, R19-R22; no effect in test 2)
VT_CPU_EXT2421 = %00100000                                    ; bit 5: EXT2421EN OA24-OA21 / ext I/O (R13); 0 for $6000 ROM (R19-R22); IRQ delay in R14
VT_CPU_SLEEP   = %00001000                                    ; bit 3: whole-chip sleep mode (R13 unconfirmed)
VT_CPU_POWOFF  = %00000100                                    ; bit 2: power control (R13); cleared to switch off in R21
VT_CPU_EXT_EN  = %00000001                                    ; bit 0: set in $A1/$21 on VT369 (IRQVS on VT18)
VT_CPU_FULL    = VT_CPU_5MHZ | VT_CPU_EXT2421 | VT_CPU_EXT_EN ; $A1
VT_CPU_NES     = VT_CPU_EXT2421 | VT_CPU_EXT_EN               ; $21

; --- VT_XIP_BUS_CTRL ($411F) ---
; Stock launch value is $12.
VT_XIP_BUS_CPU2X = %00000001 ; bit 0: CPU clock x2 vs. PPU/APU (R14; dump clears it)
VT_XIP_BUS_BIT1  = %00000010 ; bit 1: set at SPI NOR handoff (role unknown)
VT_XIP_BUS_EN    = %00010000 ; bit 4: XIP on; cleared around manual SPI (ram_0800)

; --- VT_BOOT_STRAP ($412F) ---
VT_BOOT_BYPASS = %00010000 ; bypass mask ROM init and jump straight to NOR

; --- VT_SPU_CTRL ($4162) ---
VT_SPU_RUN        = $0D ; release reset; R14 restarts at VT_SPU_VEC_RESET
VT_SPU_HOLD_RESET = $00 ; hold SPU in reset (written by stock firmware)

; ===== hwref/regs/vt_uart.toml =====
; VT369 debug UART registers ($4198-$419D; TX on Port A bit 7).
; See docs/uart.md for baud dividers and live-hardware verification.

; --- VT_UART_STAT ($4199) ---
VT_UART_TX_RDY = %00000010 ; TX FIFO ready for next byte

; ===== hwref/regs/vt_video.toml =====
; VT02+/VT36x extended PPU, CHR banking, sprite, and direct-window definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- VT_PPU_MODE1 ($2010) ---
VT_PPU_COLCOMP = %10000000 ; extended palette enable (RGB555 on VT369)
VT_PPU_V16BEN  = %01000000 ; 16-bit CHR data bus (VT16+, R3/R13 unconfirmed)
VT_PPU_SPOPEN  = %00100000 ; per-sprite 16-color/16-px select (R3/R13 unconfirmed)
VT_PPU_BKEXTEN = %00010000 ; background address extension (R3/R13); not needed with $201E b3 (R20)
VT_PPU_SPEXTEN = %00001000 ; sprite address extension (R3/R13); not needed with $201E b3 (R20)
VT_PPU_SP16EN  = %00000100 ; 4bpp sprites (R3/R13); not needed with $201E b3 (R20)
VT_PPU_BK16EN  = %00000010 ; 4bpp background (R3/R13); not needed with $201E b3 (R20)
VT_PPU_PIX16EN = %00000001 ; 16-pixel wide sprites (R3/R13 unconfirmed)

; --- VT_PPU_MODE2 ($2011) ---
; VT18 Rev A9 (R13); unconfirmed on VT369.
VT_PPU2_COLOR    = %10000000 ; VT03 color palette DMA fix
VT_PPU2_SPBACK   = %01000000 ; 1.5x sprite and background scale
VT_PPU2_VLS_240  = %00000000 ; LCD vertical lines: 240 (bits 5-4 = 00)
VT_PPU2_VLS_160  = %00010000 ; LCD vertical lines: 160 (bits 5-4 = 01)
VT_PPU2_VLS_120  = %00100000 ; LCD vertical lines: 120 (bits 5-4 = 10)
VT_PPU2_VLS_80   = %00110000 ; LCD vertical lines: 80  (bits 5-4 = 11)
VT_PPU2_EVRAMDIS = %00001000 ; disable internal VRAM (0=enable, 1=disable)
VT_PPU2_PIX2EN   = %00000100 ; B/W 2-color mode
VT_PPU2_VDADIS   = %00000010 ; composite video DAC disable (0=enable, 1=disable)
VT_PPU2_EVA12S   = %00000001 ; EVA12 source (0=$2018 b3 BKPAGE, 1=$4106 b0 HV)

; --- VT_CHR_OUTER ($2018) ---
VT_CHR_VA18_MSK = %01110000 ; CHR bank bits 10-8, 256 KiB units (launcher, R14)
VT_CHR_BKPAGE   = %00001000 ; background EVA12 page bit
VT_CHR_VRWB_MSK = %00000111 ; CPU $2007 extended RW bank (bits 2-0)

; --- VT_CHR_MASK ($201A) ---
; Bits 7-3 supply the 1 KiB bank bits above the window: $24 = 32 KiB at bank $20.
VT_CHR_256K     = %00000000 ; 256 KiB window (bits 2-0 = 000)
VT_CHR_128K     = %00000001 ; 128 KiB window
VT_CHR_64K      = %00000010 ; 64 KiB window
VT_CHR_32K      = %00000100 ; 32 KiB window
VT_CHR_16K      = %00000101 ; 16 KiB window
VT_CHR_8K       = %00000110 ; 8 KiB window
VT_CHR_HIGH_MSK = %11111000 ; fixed bank bits above the window (bits 7-3)

; --- VT_EXT_VID0 ($201C) ---
; Used only while $201E b3 = 1. Depth also scales the $2012/$2016 tile base unit.
VT_VID0_BG_4BPP  = %00000001                      ; bits 1-0 = 01: packed 4bpp BG, 32-byte tiles
VT_VID0_BG_8BPP  = %00000010                      ; bits 1-0 = 10: packed 8bpp BG, 64-byte tiles (R19, R20)
VT_VID0_HIRES    = %00000100                      ; bit 2: high-resolution mode (R1, R14)
VT_VID0_BG_1K    = %00001000                      ; bit 3: 8-bit BG tiles, 1 KiB unit; 0 = attributes give tile bits 9-8 (R19)
VT_VID0_SPR_4BPP = %00010000                      ; bits 5-4 = 01: 4bpp sprites (R1, R14)
VT_VID0_SPR_8BPP = %00100000                      ; bits 5-4 = 10: 8bpp sprites (R1, R14; 11 is 8bpp in R14)
VT_VID0_BIT6     = %01000000                      ; bit 6: set in one hi-res 8bpp mode, $E6 (R19; role unknown)
VT_VID0_SPR_1K   = %10000000                      ; bit 7: 1 KiB sprite base unit (0 = 8 KiB), 8-bit tiles
VT_VID0_NES      = VT_VID0_BG_1K | VT_VID0_SPR_1K ; $88: set by the launcher for NES games

; --- VT_EXT_VID1 ($201D) ---
VT_VID1_SPR_128 = %00000001 ; bit 0: 128 sprites and $2008 OAM page select
VT_VID1_SPR_W16 = %00000010 ; bit 1: 16-pixel-wide sprites (4bpp in R14; 8bpp in R21)
VT_VID1_SPR_H16 = %00000100 ; bit 2: 16-line sprites; b2-1 act as one size field 0-3 (R21)
VT_VID1_SPR_NEG = %00001000 ; bit 3: attr b7/b6 are Y/X bit 8, not flips (R20, R21); b5 is palette b2 (R1, R14)

; --- VT_EXT_VID2 ($201E) ---
VT_VID2_TILEBASE = %00000001 ; bit 0: tile bases from $2020-$2023, else $2016/$2012 (R14, R19)
VT_VID2_BIT1     = %00000010 ; bit 1: usually set with b0; $18 (R19) and $0A (R16) differ (role unknown)
VT_VID2_NEW_SPR  = %00000100 ; bit 2: planar 512-byte sprite table (R1, R14, R19-R21)
VT_VID2_EXT      = %00001000 ; bit 3: packed tiles + linear RGB555 palette (R14, R19, R20)
VT_VID2_BIT4     = %00010000 ; bit 4: set with SPU audio (R19) and by launchers; mutes the APU in R14

; --- Extended sprite OAM attribute bits ---
VT_SPR_TILE_HI = %00011100 ; sprite attr b4-2: tile number bits 10-8 (R1, R14, R20, R21)

; --- VT_PPU_SYNC ($2030) scanline-sync bounds (observed in bank_3d / ram_0800) ---
VT_PPU_SYNC_LO = $39 ; safe-kick lower bound
VT_PPU_SYNC_HI = $80 ; safe-kick upper bound

; ===== hwref/memory.toml =====

; --- CPU address space ---
VT_RAM               = $0000 ; 4 KiB internal RAM (the NES has the first 2 KiB)
VT_RAM_END           = $0FFF ; end of VT_RAM
VT_ONDIE_ROM         = $1000 ; 4 KiB on-die ROM (SPU and boot halves)
VT_ONDIE_ROM_END     = $1FFF ; end of VT_ONDIE_ROM
VT_SPU_ROM_IMAGE     = $1000 ; SPU ROM as the main CPU reads it
VT_SPU_ROM_IMAGE_END = $17FF ; end of VT_SPU_ROM_IMAGE
VT_BOOT_ROM          = $1800 ; main-CPU boot ROM
VT_BOOT_ROM_END      = $1FFF ; end of VT_BOOT_ROM
PPU_REGS             = $2000 ; RP2C02-compatible PPU registers
PPU_REGS_END         = $2007 ; end of PPU_REGS
VT_PPU_REGS          = $2008 ; extended PPU, CHR banking and LCDC
VT_PPU_REGS_END      = $207F ; end of VT_PPU_REGS
VT_SPU_PORTS         = $2100 ; main-CPU SPU port, role unknown
VT_SPU_PORTS_END     = $2103 ; end of VT_SPU_PORTS
VT_WIN_NTRAM         = $3000 ; direct window to PPU nametable RAM
VT_WIN_NTRAM_END     = $3FFF ; end of VT_WIN_NTRAM
APU_REGS             = $4000 ; RP2A03 APU, OAM DMA and pads
APU_REGS_END         = $401F ; end of APU_REGS
VT_DMA_REGS          = $4020 ; VT DMA; VT03 second APU removed
VT_DMA_REGS_END      = $403F ; end of VT_DMA_REGS
VT_SYS_REGS          = $4100 ; banking, CPU, math, GPIO, I2C, UART, ADC and serial
VT_SYS_REGS_END      = $41FF ; end of VT_SYS_REGS
VT_STORAGE_REGS      = $4200 ; SD/MMC and SPI NOR controllers
VT_STORAGE_REGS_END  = $43FF ; end of VT_STORAGE_REGS
VT_SPU_RAM           = $4800 ; 2 KiB RAM shared with the SPU
VT_SPU_RAM_END       = $4FFF ; end of VT_SPU_RAM
VT_WIN_CGRAM         = $5000 ; direct window to RGB555 palette RAM
VT_WIN_CGRAM_END     = $53FF ; end of VT_WIN_CGRAM
VT_WIN_CGRAM_BG      = $5000 ; 256 background colours
VT_WIN_CGRAM_BG_END  = $51FF ; end of VT_WIN_CGRAM_BG
VT_WIN_CGRAM_SPR     = $5200 ; 256 sprite colours
VT_WIN_CGRAM_SPR_END = $53FF ; end of VT_WIN_CGRAM_SPR
VT_WIN_OAM           = $5800 ; 512-byte OAM window, write-only
VT_WIN_OAM_END       = $59FF ; end of VT_WIN_OAM
VT_WRAM              = $6000 ; 8 KiB WRAM, or a ROM bank
VT_WRAM_END          = $7FFF ; end of VT_WRAM
PRG_ROM              = $8000 ; 4 x 8 KiB PRG ROM; MMC3 writes forward
PRG_ROM_END          = $FFFF ; end of PRG_ROM

; --- PPU address space ---
PPU_PATTERN          = $0000 ; pattern tables, planes 0-1 in all modes
PPU_PATTERN_END      = $1FFF ; end of PPU_PATTERN
PATTERN_0            = $0000 ; pattern table 0
PATTERN_0_END        = $0FFF ; end of PATTERN_0
PATTERN_1            = $1000 ; pattern table 1
PATTERN_1_END        = $1FFF ; end of PATTERN_1
PPU_NTRAM            = $2000 ; 2 KiB nametable RAM, selectable mirroring
PPU_NTRAM_END        = $2FFF ; end of PPU_NTRAM
NAMETABLE_0          = $2000 ; nametable 0
NAMETABLE_0_END      = $23FF ; end of NAMETABLE_0
NAMETABLE_1          = $2400 ; nametable 1
NAMETABLE_1_END      = $27FF ; end of NAMETABLE_1
NAMETABLE_2          = $2800 ; nametable 2
NAMETABLE_2_END      = $2BFF ; end of NAMETABLE_2
NAMETABLE_3          = $2C00 ; nametable 3
NAMETABLE_3_END      = $2FFF ; end of NAMETABLE_3
PPU_CGRAM            = $3C00 ; 512 RGB555 colours in extended modes
PPU_CGRAM_END        = $3FFF ; end of PPU_CGRAM
PPU_SPLIT_PAL_LO     = $3F00 ; split palette, low bytes
PPU_SPLIT_PAL_LO_END = $3F7F ; end of PPU_SPLIT_PAL_LO
PPU_PALETTE          = $3F00 ; 2bpp palettes; backdrop entries mirror
PPU_PALETTE_END      = $3F1F ; end of PPU_PALETTE
PALETTE_BG           = $3F00 ; 4 background palettes
PALETTE_BG_END       = $3F0F ; end of PALETTE_BG
PALETTE_SPR          = $3F10 ; 4 sprite palettes
PALETTE_SPR_END      = $3F1F ; end of PALETTE_SPR
PPU_SPLIT_PAL_HI     = $3F80 ; split palette, high bytes
PPU_SPLIT_PAL_HI_END = $3FFF ; end of PPU_SPLIT_PAL_HI
PPU_PATTERN_HI       = $4000 ; VT03 4bpp pattern planes 2-3
PPU_PATTERN_HI_END   = $5FFF ; end of PPU_PATTERN_HI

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
