; Generated from hwref/regs/apu.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; Standard NES 2A03 APU and controller register addresses ($4000-$4013, $4015-$4017).

APU_SQ1_VOL    = $4000 ; APU pulse 1 duty/halt/volume (observed in flash games)
APU_SQ1_SWEEP  = $4001 ; APU pulse 1 sweep (observed in flash games)
APU_SQ1_LO     = $4002 ; APU pulse 1 timer low (observed in flash games)
APU_SQ1_HI     = $4003 ; APU pulse 1 timer high / length (observed in flash games)
APU_SQ2_VOL    = $4004 ; APU pulse 2 duty/halt/volume
APU_SQ2_SWEEP  = $4005 ; APU pulse 2 sweep
APU_SQ2_LO     = $4006 ; APU pulse 2 timer low
APU_SQ2_HI     = $4007 ; APU pulse 2 timer high / length
APU_TRI_LINEAR = $4008 ; APU triangle linear counter (observed in flash games)
APU_TRI_LO     = $400A ; APU triangle timer low (observed in flash games)
APU_TRI_HI     = $400B ; APU triangle timer high / length (observed in flash games)
APU_NOISE_VOL  = $400C ; APU noise halt/volume (observed in flash games)
APU_NOISE_LO   = $400E ; APU noise mode/period (observed in flash games)
APU_NOISE_HI   = $400F ; APU noise length counter (observed in flash games)
APU_DMC_FREQ   = $4010 ; APU DMC IRQ, loop, rate
APU_DMC_RAW    = $4011 ; APU DMC 7-bit direct load (observed in flash games)
APU_DMC_ADDR   = $4012 ; APU DMC sample address ($C000 + $40*n; flash games)
APU_DMC_LEN    = $4013 ; APU DMC sample length ($10*n + 1; flash games)
APU_STATUS     = $4015 ; APU channel enable (W) / status and IRQ flags (R)
JOY1           = $4016 ; controller 1 strobe (W) / serial data (R)
JOY2_FRAME     = $4017 ; APU frame counter (W) / controller 2 data (R)
