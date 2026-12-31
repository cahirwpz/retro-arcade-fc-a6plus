; VT02+/VT36x extended PPU, CHR banking, and LCDC bit definitions.
; ca65 header (address equates live in regs/vt_ppu.inc, shared with da65).
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

.include "regs/vt_ppu.inc"

; --- VT_PPU_MODE1 ($2010) bits (R3, R13, R14; bit 7 observed in bank_3e) ---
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

; --- VT_CHR_OUTER ($2018) bits (R3, R13, R14) ---
VT_CHR_VA18_MSK  = %01110000    ; CHR bank bits 10-8, 256 KiB units (launcher, R14)
VT_CHR_BKPAGE    = %00001000    ; background EVA12 page bit
VT_CHR_VRWB_MSK  = %00000111    ; CPU $2007 extended RW bank (bits 2-0)

; --- VT_CHR_MASK ($201A) CHR window size; matches the launcher tables and R14 ---
; Bits 7-3 supply the 1 KiB bank bits above the window: $24 = 32 KiB at bank $20.
VT_CHR_256K      = %00000000    ; 256 KiB window (bits 2-0 = 000)
VT_CHR_128K      = %00000001    ; 128 KiB window
VT_CHR_64K       = %00000010    ; 64 KiB window
VT_CHR_32K       = %00000100    ; 32 KiB window
VT_CHR_16K       = %00000101    ; 16 KiB window
VT_CHR_8K        = %00000110    ; 8 KiB window
VT_CHR_HIGH_MSK  = %11111000    ; fixed bank bits above the window (bits 7-3)

; --- VT_EXT_VID0 ($201C) bits (R14; $32 in bank_7f page 1, $10 in bank_3e) ---
; Used only while $201E b3 = 1. Depth also scales the $2012/$2016 tile base unit.
VT_VID0_BG_4BPP  = %00000001    ; bits 1-0 = 01: packed 4bpp BG, 32-byte tiles
VT_VID0_BG_8BPP  = %00000010    ; bits 1-0 = 10: packed 8bpp BG, 64-byte tiles
VT_VID0_HIRES    = %00000100    ; bit 2: high-resolution mode (R1, R14)
VT_VID0_BG_1K    = %00001000    ; bit 3: 1 KiB BG base unit (0 = 8 KiB), 8-bit tile numbers
VT_VID0_SPR_4BPP = %00010000    ; bits 5-4 = 01: 4bpp sprites (R1, R14)
VT_VID0_SPR_8BPP = %00100000    ; bits 5-4 = 10: 8bpp sprites (R1, R14; 11 is 8bpp in R14)
VT_VID0_SPR_1K   = %10000000    ; bit 7: 1 KiB sprite base unit (0 = 8 KiB), 8-bit tiles
VT_VID0_NES      = VT_VID0_BG_1K | VT_VID0_SPR_1K ; $88: set by the launcher for NES games

; --- VT_EXT_VID1 ($201D) bits (R14; $09 in bank_7f page 1) ---
VT_VID1_SPR_128  = %00000001    ; bit 0: 128 sprites and $2008 OAM page select
VT_VID1_SPR_W16  = %00000010    ; bit 1: 16-pixel-wide sprites (4bpp in R14; 8bpp $0F in rtvgc300)
VT_VID1_SPR_H16  = %00000100    ; bit 2: 16-line sprites (128B 4bpp/8x16; 16x16 8bpp open)
VT_VID1_SPR_NEG  = %00001000    ; bit 3: attr b7-6 are Y/X sign, not flips; b5 is
                                ; palette bit 2, not priority (R1, R14)
VT_SPR_TILE_HI   = %00011100    ; sprite attr b4-2: tile number bits 10-8 (R1, R14)

; --- VT_EXT_VID2 ($201E) bits (R1, R14; $0A in bank_3e, $0B in bank_7f page 1) ---
VT_VID2_TILEBASE = %00000001    ; bit 0: tile bases from $2020-$2023, else $2016 (or
                                ; $2012 if the PPUCTRL table bit is set) (R14)
VT_VID2_BIT1     = %00000010    ; bit 1: set in stock extended modes (role unknown)
VT_VID2_NEW_SPR  = %00000100    ; bit 2: planar 512-byte sprite table (R1, R14)
VT_VID2_EXT      = %00001000    ; bit 3: packed tiles + linear RGB555 palette (R14)
VT_VID2_BIT4     = %00010000    ; bit 4: launcher sets it for SD games; mutes the APU in R14

; --- Direct CPU windows into PPU memory ---
VT_WIN_NTRAM     = $3000        ; $3000-$3FFF: PPU $2000-$2FFF (dump, R1, R14)
VT_WIN_CGRAM     = $5000        ; $5000-$53FF: PPU $3C00-$3FFF palette (dump, R3, R14)
VT_WIN_OAM       = $5800        ; $5800-$59FF: 512-byte OAM, write-only (R14 unconfirmed)

; --- VT_PPU_SYNC ($2030) scanline-sync bounds (observed in bank_3d / ram_0800) ---
VT_PPU_SYNC_LO   = $39          ; safe-kick lower bound
VT_PPU_SYNC_HI   = $80          ; safe-kick upper bound
