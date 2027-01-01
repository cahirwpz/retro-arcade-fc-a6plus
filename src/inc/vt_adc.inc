; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_ADC_INC__
__VT_ADC_INC__ = 1

; ===== hwref/regs/vt_adc.toml =====
; VT369 analog-to-digital converter ($41B0-$41B9).
; Roles come from R19 and R21; the A6Plus firmware never uses it. See docs/peripherals.md.

; --- Registers ---
VT_ADC_SETUP0  = $41B0 ; ADC setup 0 ($06 or $07; R19, R21; bit roles unknown)
VT_ADC_SETUP1  = $41B1 ; ADC setup 1 (R21; role unknown)
VT_ADC_CHANNEL = $41B2 ; ADC input select candidate ($38, $39; R19, R21)
VT_ADC_CTRL    = $41B7 ; ADC start (W: $01 then $05), done flag (R; R19, R21)
VT_ADC_RES_LO  = $41B8 ; ADC result low (R19)
VT_ADC_RES_HI  = $41B9 ; ADC result high, two's complement; EOR $80 gives 0-255 (R19, R21)

; --- VT_ADC_CTRL ($41B7) ---
VT_ADC_EN    = %00000001 ; bit 0: enable, written first
VT_ADC_START = %00000100 ; bit 2: W start, R conversion done

.endif
