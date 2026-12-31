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
APU_SQ2_VOL     = $4004 ; APU pulse 2 duty/volume
APU_SQ2_SWEEP   = $4005 ; APU pulse 2 sweep
APU_SQ2_LO      = $4006 ; APU pulse 2 timer low
APU_SQ2_HI      = $4007 ; APU pulse 2 timer high / length
APU_DMC_FREQ    = $4010 ; APU DMC IRQ, loop, rate
OAMDMA          = $4014 ; OAM DMA page trigger
APU_STATUS      = $4015 ; APU channel enable / status
JOY1            = $4016 ; controller 1 strobe / data
JOY2_FRAME      = $4017 ; controller 2 data / APU frame counter
