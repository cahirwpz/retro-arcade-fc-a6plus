; Standard NES 2C02 PPU and 2A03 APU/DMA/joypad register addresses.
; Shared by da65 (ASMINC) and ca65; keep an inline ";" comment on every equate.

; --- Standard NES PPU ($2000-$2007) ---
PPUCTRL         = $2000 ; PPU control register (NMI enable, sprite/BG tables)
PPUMASK         = $2001 ; PPU mask register (rendering enable)
PPUSTATUS       = $2002 ; PPU status register (bit 7 vblank)
OAMADDR         = $2003 ; OAM address port
OAMDATA         = $2004 ; OAM data port
PPUSCROLL       = $2005 ; PPU scroll position register
PPUADDR         = $2006 ; PPU VRAM address register
PPUDATA         = $2007 ; PPU VRAM data port

; --- Standard NES APU / DMA / Joypads ($4000-$4017) ---
APU_SQ1_VOL     = $4000 ; APU pulse 1 duty/volume (observed in flash games)
APU_SQ1_SWEEP   = $4001 ; APU pulse 1 sweep (observed in flash games)
APU_SQ1_LO      = $4002 ; APU pulse 1 timer low (observed in flash games)
APU_SQ1_HI      = $4003 ; APU pulse 1 timer high / length (observed in flash games)
APU_SQ2_VOL     = $4004 ; APU pulse 2 duty/volume
APU_SQ2_SWEEP   = $4005 ; APU pulse 2 sweep
APU_SQ2_LO      = $4006 ; APU pulse 2 timer low
APU_SQ2_HI      = $4007 ; APU pulse 2 timer high / length
APU_TRI_LINEAR  = $4008 ; APU triangle linear counter (observed in flash games)
APU_TRI_LO      = $400A ; APU triangle timer low (observed in flash games)
APU_TRI_HI      = $400B ; APU triangle timer high / length (observed in flash games)
APU_NOISE_VOL   = $400C ; APU noise volume/envelope (observed in flash games)
APU_NOISE_LO    = $400E ; APU noise mode/period (observed in flash games)
APU_NOISE_HI    = $400F ; APU noise length counter (observed in flash games)
APU_DMC_FREQ    = $4010 ; APU DMC IRQ, loop, rate
APU_DMC_RAW     = $4011 ; APU DMC direct load (observed in flash games)
APU_DMC_ADDR    = $4012 ; APU DMC sample address (observed in flash games)
APU_DMC_LEN     = $4013 ; APU DMC sample length (observed in flash games)
OAMDMA          = $4014 ; OAM DMA page trigger
APU_STATUS      = $4015 ; APU channel enable / status
JOY1            = $4016 ; controller 1 strobe / data
JOY2_FRAME      = $4017 ; controller 2 data / APU frame counter
