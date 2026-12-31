; Standard NES 2A03 APU and controller bit definitions.
; ca65 header (address equates live in regs/apu.inc, shared with da65).

.include "regs/apu.inc"

; --- APU_SQ1_VOL ($4000), APU_SQ2_VOL ($4004), APU_NOISE_VOL ($400C) bits ---
SQ_DUTY_12        = %00000000   ; pulse duty: 12.5%
SQ_DUTY_25        = %01000000   ; pulse duty: 25%
SQ_DUTY_50        = %10000000   ; pulse duty: 50%
SQ_DUTY_75        = %11000000   ; pulse duty: 75% (25% inverted)
SQ_DUTY_MASK      = %11000000   ; pulse duty field (bits 7-6)
VOL_HALT          = %00100000   ; envelope loop / length counter halt
VOL_CONSTANT      = %00010000   ; constant volume (0 = envelope decay)
VOL_MASK          = %00001111   ; volume / envelope period (bits 3-0)

; --- APU_SQ1_SWEEP ($4001), APU_SQ2_SWEEP ($4005) bits ---
SWEEP_ON          = %10000000   ; enable frequency sweep
SWEEP_PERIOD_MASK = %01110000   ; divider period (bits 6-4)
SWEEP_NEGATE      = %00001000   ; negate sweep (pitch up)
SWEEP_SHIFT_MASK  = %00000111   ; shift count (bits 2-0)

; --- APU_*_HI ($4003, $4007, $400B, $400F) bits ---
LEN_INDEX_MASK    = %11111000   ; length counter table index (bits 7-3)
TIMER_HI_MASK     = %00000111   ; timer high bits 10-8 (bits 2-0)

; --- APU_TRI_LINEAR ($4008) bits ---
TRI_HALT          = %10000000   ; length counter halt / linear counter control
TRI_LINEAR_MASK   = %01111111   ; linear counter reload value (bits 6-0)

; --- APU_NOISE_LO ($400E) bits ---
NOISE_PERIODIC    = %10000000   ; short 93-step periodic noise mode
NOISE_PERIOD_MASK = %00001111   ; noise period table index (bits 3-0)

; --- APU_DMC_FREQ ($4010) & APU_DMC_RAW ($4011) bits ---
DMC_IRQ           = %10000000   ; assert IRQ when sample completes
DMC_LOOP          = %01000000   ; loop sample playback
DMC_RATE_MASK     = %00001111   ; DMC rate table index (bits 3-0)
DMC_RAW_MASK      = %01111111   ; 7-bit DAC direct load (bits 6-0)

; --- APU_STATUS ($4015) read/write bits ---
APU_DMC_IRQ       = %10000000   ; R: DMC IRQ flag active
APU_FRAME_IRQ     = %01000000   ; R: frame counter IRQ active (cleared on read)
APU_EN_DMC        = %00010000   ; RW: DMC channel enable / active
APU_EN_NOISE      = %00001000   ; RW: noise channel enable / active
APU_EN_TRI        = %00000100   ; RW: triangle channel enable / active
APU_EN_SQ2        = %00000010   ; RW: pulse 2 channel enable / active
APU_EN_SQ1        = %00000001   ; RW: pulse 1 channel enable / active

; --- JOY2_FRAME ($4017) write bits ---
FRAME_5STEP       = %10000000   ; 5-step APU frame sequencer
FRAME_IRQ_OFF     = %01000000   ; inhibit APU frame IRQ

; --- JOY1 ($4016) / JOY2 ($4017) strobe, serial bit, and shifted buttons ---
JOY_STROBE        = %00000001   ; W ($4016): latch shift registers
JOY_DATA_BIT      = %00000001   ; R ($4016/$4017): next serial button bit
BUTTON_A          = %10000000
BUTTON_B          = %01000000
BUTTON_SELECT     = %00100000
BUTTON_START      = %00010000
BUTTON_UP         = %00001000
BUTTON_DOWN       = %00000100
BUTTON_LEFT       = %00000010
BUTTON_RIGHT      = %00000001
