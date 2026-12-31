; VT02+/VT36x extended PPU, CHR banking, and LCDC bit definitions.
; ca65 header (address equates live in regs/vt_ppu.inc, shared with da65).

.include "regs/vt_ppu.inc"

; --- VT_PPU_MODE ($2010) bits ---
VT_PPU_MODE_4BPP = %10000000    ; enable packed 4bpp tiles + RGB555 palettes ($5000/$5200)

; --- VT_PPU_2030 scanline-sync bounds (observed in bank_3d / ram_0800) ---
VT_PPU_SYNC_LO  = $39           ; safe-kick lower bound
VT_PPU_SYNC_HI  = $80           ; safe-kick upper bound
