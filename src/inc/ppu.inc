; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __PPU_INC__
__PPU_INC__ = 1

; ===== hwref/regs/ppu.toml =====
; Standard NES 2C02 PPU register addresses, bits, PPU memory map, and OAM constants.

; --- Registers ---
PPUCTRL   = $2000 ; PPU control register (NMI enable, sprite/BG tables)
PPUMASK   = $2001 ; PPU mask register (rendering enable, emphasis)
PPUSTATUS = $2002 ; PPU status register (bit 7 vblank; clears latch)
OAMADDR   = $2003 ; OAM address port
OAMDATA   = $2004 ; OAM data port; reads do not return OAM on the A6Plus (R27)
PPUSCROLL = $2005 ; PPU scroll position register (write x2: X, Y)
PPUADDR   = $2006 ; PPU VRAM address register (write x2: hi, lo)
PPUDATA   = $2007 ; PPU VRAM data port
OAMDMA    = $4014 ; OAM DMA page trigger ($xx00-$xxFF -> OAM)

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
STATUS_OVERFLOW = %00100000 ; sprite overflow; always set on the A6Plus (R27)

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

.endif
