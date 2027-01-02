; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_DMA_INC__
__VT_DMA_INC__ = 1

; ===== hwref/regs/vt_dma.toml =====
; VT02+/VT36x extended OAM and bulk VRAM DMA register definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- Registers ---
VT_DMA_SRC_LO = $4024 ; VT36x DMA source low byte (write after $4034, which reloads it; R1, R14)
VT_DMA_CTRL   = $4034 ; VT02+/VT36x DMA target (b0), length (b3-1), source b7-4 (dump, R1, R3, R13, R14)
VT_DMA_EXT    = $412D ; VT36x DMA extension control ($03 R19-R21, $02 R16, $00 off)
VT_SPR_DMA_HI = $4201 ; 512-byte OAM DMA page (R1, R14), but copied nothing in R27; VT389 source high byte (R21)

; --- VT_DMA_CTRL ($4034) ---
; VRAM DMA writes from the last $2006 address and steps it by 1 or 32 (PPUCTRL b2).
; Later $4014 writes continue at the next VRAM or OAM address (R19-R21).
VT_DMA_OAM      = %00000000 ; OAM DMA mode ($2004, paired with $4024/$4014)
VT_DMA_VRAM     = %00000001 ; bulk VRAM DMA mode ($2007; works on the console, R27)
VT_DMA_LEN_256  = %00000000 ; 256-byte transfer (bits 3-1 = 000)
VT_DMA_LEN_2    = %00000010 ; bits 3-1 = 001: 2 bytes in R14, but 256 on the console (R27)
VT_DMA_LEN_4    = %00000100 ; bits 3-1 = 010: 4 bytes in R14, but 256 on the console (R27)
VT_DMA_LEN_8    = %00000110 ; bits 3-1 = 011: 8 bytes in R14, but 256 on the console (R27)
VT_DMA_LEN_16   = %00001000 ; 16-byte transfer (bits 3-1 = 100)
VT_DMA_LEN_32   = %00001010 ; 32-byte transfer (bits 3-1 = 101)
VT_DMA_LEN_64   = %00001100 ; 64-byte transfer (bits 3-1 = 110)
VT_DMA_LEN_128  = %00001110 ; 128-byte transfer (bits 3-1 = 111)
VT_DMA_SRC_MASK = %11110000 ; bits 7-4: source address bits 7-4 (bank_3f, R1, R14)

; --- VT_DMA_EXT ($412D) ---
; R19-R21 set $03 for VRAM and OAM DMA. R16 and R18 set $02 for VRAM DMA only.
; With b1 = 0, DMA starts at source low byte 0 and ignores $4024 (R27; $00 in R14).
; With b0 = 1, DMA from $6000 reads something else than WRAM; internal RAM works (R27).
VT_DMA_EXT_VRAM = $02 ; written by bank_3f before $4034/$4024 VRAM DMA
VT_DMA_EXT_GAME = $03 ; set once for VRAM and OAM DMA (R19-R21)
VT_DMA_EXT_OFF  = $00 ; written by the stock menu before a game launch

.endif
