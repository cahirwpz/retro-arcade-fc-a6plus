; Generated from hwref/regs/vt_adc.toml by tools/hwref.py — do not edit.
; VT369 analog-to-digital converter ($41B0-$41B9).
; Roles come from R19 and R21; the A6Plus firmware never uses it. See docs/peripherals.md.

.ifndef __VT_ADC_INC__
__VT_ADC_INC__ = 1

.include "regs/vt_adc.inc"

; --- VT_ADC_CTRL ($41B7) ---
VT_ADC_EN    = %00000001 ; bit 0: enable, written first
VT_ADC_START = %00000100 ; bit 2: W start, R conversion done

.endif
