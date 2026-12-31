; VT02+/VT36x extended PPU, CHR banking, and LCDC bit definitions.
; ca65 header (address equates live in regs/vt_ppu.inc, shared with da65).

.include "regs/vt_ppu.inc"

; --- VT_PPU_MODE1 ($2010) bits (R3, R13; bit 7 observed in bank_3e) ---
VT_PPU_COLCOMP   = %10000000    ; extended palette enable (RGB555 on VT369)
VT_PPU_V16BEN    = %01000000    ; 16-bit CHR data bus (VT16+, R3/R13 unconfirmed)
VT_PPU_SPOPEN    = %00100000    ; per-sprite 16-color/16-px select (R3/R13 unconfirmed)
VT_PPU_BKEXTEN   = %00010000    ; background address extension (R3/R13 unconfirmed)
VT_PPU_SPEXTEN   = %00001000    ; sprite address extension (R3/R13 unconfirmed)
VT_PPU_SP16EN    = %00000100    ; 4bpp sprites (R3/R13 unconfirmed)
VT_PPU_BK16EN    = %00000010    ; 4bpp background (R3/R13 unconfirmed)
VT_PPU_PIX16EN   = %00000001    ; 16-pixel wide sprites (R3/R13 unconfirmed)

; --- VT_PPU_MODE2 ($2011) bits (VT18 Rev A9, R13 unconfirmed on VT369) ---
VT_PPU2_COLOR    = %10000000    ; VT03 color palette DMA fix
VT_PPU2_SPBACK   = %01000000    ; 1.5x sprite and background scale
VT_PPU2_VLS_240  = %00000000    ; LCD vertical lines: 240 (bits 5-4 = 00)
VT_PPU2_VLS_160  = %00010000    ; LCD vertical lines: 160 (bits 5-4 = 01)
VT_PPU2_VLS_120  = %00100000    ; LCD vertical lines: 120 (bits 5-4 = 10)
VT_PPU2_VLS_80   = %00110000    ; LCD vertical lines: 80  (bits 5-4 = 11)
VT_PPU2_EVRAMDIS = %00001000    ; disable internal VRAM (0=enable, 1=disable)
VT_PPU2_PIX2EN   = %00000100    ; B/W 2-color mode
VT_PPU2_VDADIS   = %00000010    ; composite video DAC disable (0=enable, 1=disable)
VT_PPU2_EVA12S   = %00000001    ; EVA12 source (0=$2018 b3 BKPAGE, 1=$4106 b0 HV)

; --- VT_CHR_OUTER ($2018) bits (R3, R13) ---
VT_CHR_BKPAGE    = %00001000    ; background EVA12 page bit
VT_CHR_VRWB_MSK  = %00000111    ; CPU $2007 extended RW bank (bits 2-0)

; --- VT_EXT_VID2 ($201E) bits (R1) ---
VT_VID2_NEW_SPR  = %00000100    ; bit 2: VT369 new sprite mode (R1)

; --- VT_PPU_SYNC ($2030) scanline-sync bounds (observed in bank_3d / ram_0800) ---
VT_PPU_SYNC_LO   = $39          ; safe-kick lower bound
VT_PPU_SYNC_HI   = $80          ; safe-kick upper bound
