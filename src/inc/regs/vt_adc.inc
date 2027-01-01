; Generated from hwref/regs/vt_adc.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT369 analog-to-digital converter ($41B0-$41B9).
; Roles come from R19 and R21; the A6Plus firmware never uses it. See docs/peripherals.md.

VT_ADC_SETUP0  = $41B0 ; ADC setup 0 ($06 or $07; R19, R21; bit roles unknown)
VT_ADC_SETUP1  = $41B1 ; ADC setup 1 (R21; role unknown)
VT_ADC_CHANNEL = $41B2 ; ADC input select candidate ($38, $39; R19, R21)
VT_ADC_CTRL    = $41B7 ; ADC start (W: $01 then $05), done flag (R; R19, R21)
VT_ADC_RES_LO  = $41B8 ; ADC result low (R19)
VT_ADC_RES_HI  = $41B9 ; ADC result high, two's complement; EOR $80 gives 0-255 (R19, R21)
