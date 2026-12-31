; Standard NES 2C02 PPU, 2A03 APU/joypad, and MMC3 register & bit definitions.
; ca65 header (address equates live in regs/nes.inc, shared with da65).

.include "regs/nes.inc"

; --- PPUCTRL ($2000) bits ---
CTRL_NMI        = %10000000     ; NMI at start of vblank
CTRL_EXT_OUT    = %01000000     ; PPU master/slave select
CTRL_SPR_8X16   = %00100000     ; 8x16 sprites (0 = 8x8)
CTRL_BG_1000    = %00010000     ; background pattern table at $1000
CTRL_SPR_1000   = %00001000     ; sprite pattern table at $1000
CTRL_INC_32     = %00000100     ; PPUDATA step +32 down (0 = +1 across)
CTRL_NT_2000    = %00000000     ; base nametable $2000
CTRL_NT_2400    = %00000001     ; base nametable $2400
CTRL_NT_2800    = %00000010     ; base nametable $2800
CTRL_NT_2C00    = %00000011     ; base nametable $2C00

; --- PPUMASK ($2001) bits ---
MASK_EMPH_B     = %10000000     ; emphasize blue
MASK_EMPH_G     = %01000000     ; emphasize green
MASK_EMPH_R     = %00100000     ; emphasize red
MASK_SHOW_SPR   = %00010000     ; show sprites
MASK_SHOW_BG    = %00001000     ; show background
MASK_SPR_LEFT   = %00000100     ; show sprites in leftmost 8 pixels
MASK_BG_LEFT    = %00000010     ; show background in leftmost 8 pixels
MASK_GREY       = %00000001     ; greyscale
MASK_BG         = MASK_SHOW_BG | MASK_BG_LEFT
MASK_SPR        = MASK_SHOW_SPR | MASK_SPR_LEFT

; --- PPUSTATUS ($2002) bits ---
STATUS_VBLANK   = %10000000     ; vblank active (cleared on read)
STATUS_SPR0     = %01000000     ; sprite 0 hit
STATUS_OVERFLOW = %00100000     ; sprite overflow

; --- JOY2_FRAME ($4017) write bits ---
FRAME_5STEP     = %10000000     ; 5-step APU frame sequencer
FRAME_IRQ_OFF   = %01000000     ; inhibit APU frame IRQ

; --- JOY1 ($4016) strobe and shifted button bits (A read first -> bit 7) ---
JOY_STROBE      = %00000001
BUTTON_A        = %10000000
BUTTON_B        = %01000000
BUTTON_SELECT   = %00100000
BUTTON_START    = %00010000
BUTTON_UP       = %00001000
BUTTON_DOWN     = %00000100
BUTTON_LEFT     = %00000010
BUTTON_RIGHT    = %00000001

; --- MMC3 compatibility write ports ($8000-$E001; R10) ---
; Excluded from regs/nes.inc because $8000-$FFFF overlap PRG ROM in da65.
MMC3_BANK_SEL   = $8000         ; bank register select (bits 2-0) + PRG/CHR invert
MMC3_BANK_DATA  = $8001         ; bank register data
MMC3_MIRROR     = $A000         ; nametable mirroring (0=vertical, 1=horizontal)
MMC3_WRAM_CTRL  = $A001         ; PRG RAM protect/enable
MMC3_IRQ_LATCH  = $C000         ; scanline IRQ counter reload value
MMC3_IRQ_RELOAD = $C001         ; scanline IRQ counter reload trigger
MMC3_IRQ_DIS    = $E000         ; scanline IRQ disable and ack
MMC3_IRQ_EN     = $E001         ; scanline IRQ enable

MMC3_MIRROR_V   = %00000000     ; vertical mirroring
MMC3_MIRROR_H   = %00000001     ; horizontal mirroring
MMC3_WRAM_EN    = %10000000     ; enable $6000-$7FFF WRAM
MMC3_WRAM_RO    = %01000000     ; write-protect $6000-$7FFF WRAM
