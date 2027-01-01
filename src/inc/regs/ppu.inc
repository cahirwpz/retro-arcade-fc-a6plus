; Generated from hwref/regs/ppu.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; Standard NES 2C02 PPU and OAM DMA register addresses ($2000-$2007, $4014).

PPUCTRL   = $2000 ; PPU control register (NMI enable, sprite/BG tables)
PPUMASK   = $2001 ; PPU mask register (rendering enable, emphasis)
PPUSTATUS = $2002 ; PPU status register (bit 7 vblank; clears latch)
OAMADDR   = $2003 ; OAM address port
OAMDATA   = $2004 ; OAM data port
PPUSCROLL = $2005 ; PPU scroll position register (write x2: X, Y)
PPUADDR   = $2006 ; PPU VRAM address register (write x2: hi, lo)
PPUDATA   = $2007 ; PPU VRAM data port
OAMDMA    = $4014 ; OAM DMA page trigger ($xx00-$xxFF -> OAM)
