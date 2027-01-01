; Generated from hwref/regs/spu.toml by tools/hwref.py — do not edit.
; VT369 sound CPU (vt3xx_spu) MMIO bits and ADPCM slot offsets.
; Included via spu_hw.inc, which adds the SPU custom instruction macros.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

.ifndef __SPU_DEFS_INC__
__SPU_DEFS_INC__ = 1

.include "regs/spu.inc"

; --- SPU_TMR_CTRL ($2102) ---
SPU_TMR_EN     = %00000001 ; $2102 bit 0: enable sample timer
SPU_TMR_IRQ_EN = %00000010 ; $2102 bit 1: assert SPU 6502 IRQ on expiry

; --- SPU_ADPCM_ADDR_HI ($2400) ---
; SPU RAM is 8 KiB ($0000-$1FFF), so bits 4-0 pick the RAM page ($18 = $1800-$18FF).
; Bit 7 = 1 ($98) decodes ADPCM on silicon; 0 ($18) left ADPCM slot untouched and returned 0.
; Bits 6-5 are unknown (SROM_SYN_PAGE is ORed into $2400). R1/R14 mask with &$1FFF.
SPU_ADPCM_DEC_EN   = %10000000 ; bit 7: 1 = ADPCM decoder ($98), 0 = synth path ($18)
SPU_ADPCM_PAGE_MSK = %00011111 ; bits 4-0: 256-byte SPU RAM page ($00-$1F)

; --- ADPCM decoder 8-byte RAM slot offsets (R14) ---
; A frame is one lead byte and 24 data bytes (48 nibbles, low first); lead $FF ends a sample.
; With s = step from the R14 table, p1 = last output and p2 = the one before:
; filter 0 = s, 1 = s + p1, 2 = s + 2*p1 - p2, 3 = s + p1 - p2/2 (8-bit wrap).
; The result is output * volume in R14; the console returned twice that ($0700 for 14, $40).
SPU_ADPCM_ST_LEAD = 0 ; b3-0 step, b5-4 filter, b7/b6 step +2/-1 from nibble 24
SPU_ADPCM_ST_DATA = 1 ; current data byte (2 nibbles)
SPU_ADPCM_ST_VOL  = 2 ; volume (bits 6-0)
SPU_ADPCM_ST_PREV = 3 ; output before last (signed 8-bit)
SPU_ADPCM_ST_LAST = 4 ; last output (signed 8-bit)
SPU_ADPCM_ST_POS  = 5 ; nibble position 0-47; decoder increments it

.endif
