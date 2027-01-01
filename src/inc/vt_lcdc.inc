; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_LCDC_INC__
__VT_LCDC_INC__ = 1

; ===== hwref/regs/vt_lcdc.toml =====
; VT369 LCD controller (LCDC) geometry, scaling, and timing registers ($2040-$2049).
; See docs/boards/a6plus/panel.md for active board panel timings.

; --- Registers ---
VT_LCDC_REG0 = $2040 ; LCD active width, low byte ($40 = 320, $A0 = 160, $80 = 128; R1 table, R16-R23)
VT_LCDC_REG1 = $2041 ; VT369 LCDC scan setup, paired with $2047 (LCD size/rotation in R14; active on hw)
VT_LCDC_REG2 = $2042 ; VT369 LCDC geometry/scaling/timing reg 2 (R1; active on hw)
VT_LCDC_REG3 = $2043 ; VT369 LCDC first visible column + 64 (row if rotated; R14; active on hw)
VT_LCDC_REG4 = $2044 ; VT369 LCDC geometry/scaling/timing reg 4 (R1; active on hw)
VT_LCDC_REG5 = $2045 ; VT369 LCDC geometry/scaling/timing reg 5 (R1; active on hw)
VT_LCDC_REG6 = $2046 ; VT369 LCDC first visible row (column if rotated; R14; active on hw)
VT_LCDC_REG7 = $2047 ; VT369 LCDC scan setup, paired with $2041 (R1, R14; active on hw)
VT_LCDC_REG8 = $2048 ; VT369 LCDC geometry/scaling/timing reg 8 (R1; active on hw)
VT_LCDC_REG9 = $2049 ; VT369 LCDC reg 9; write last, it applies $2040-$2048 (R1, R14)

.endif
