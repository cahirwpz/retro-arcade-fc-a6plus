; Main-CPU view of the VT369 sound CPU (vt3xx_spu): mailbox bits for the stock SPU ROM.
; memory.inc holds the shared RAM window, vector slots, mailbox and entry points.
; See docs/spu.md for bus isolation and docs/spu-rom.md for the mailbox.

.include "vt_sys.inc"
.include "memory.inc"

; --- Stock SPU ROM mailbox bits (software convention, not hardware) ---
VT_SPU_CH0_MASK   = %00000001   ; stock ROM mailbox channel 0 bit
VT_SPU_CH1_MASK   = %00000010   ; stock ROM mailbox channel 1 bit
VT_SPU_CH2_MASK   = %00000100   ; stock ROM mailbox channel 2 bit
VT_SPU_CH3_MASK   = %00001000   ; stock ROM mailbox channel 3 bit
VT_SPU_OUT_MONO   = %00000000   ; stock ROM mono mix
VT_SPU_OUT_STEREO = %00000001   ; stock ROM stereo (Ch 0-1 on DAC 0, Ch 2-3 on DAC 1)
