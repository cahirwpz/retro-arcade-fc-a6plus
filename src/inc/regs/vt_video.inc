; Generated from hwref/regs/vt_video.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT02+/VT36x extended PPU, CHR banking, and sprite register addresses ($2008-$2030, $2050-$2051).
; External references (R1 MAME, R3 NESdev, R13 VRT VT18, R14 NRS) live in docs/references.md.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

VT_SPR_HIGH     = $2008 ; OAM page for $2004 (b0; needs $201D b0, flips after 256 bytes; R1, R14)
VT_PPU_MODE1    = $2010 ; extended PPU/graphics mode control 1 (COLCOMP/4bpp; R3, R13)
VT_PPU_MODE2    = $2011 ; extended PPU control 2 (LCD lines/VDAEN/EVA12S; R3, R13 unconfirmed)
VT_CHR_BANK2    = $2012 ; 1 KiB CHR bank 2 / R2; alternate tile base with $201E b3 (R3, R13, R14)
VT_CHR_BANK3    = $2013 ; 1 KiB CHR bank 3 / R3 (R3, R13)
VT_CHR_BANK4    = $2014 ; 1 KiB CHR bank 4 / R4 (R3, R13)
VT_CHR_BANK5    = $2015 ; 1 KiB CHR bank 5 / R5 (R3, R13)
VT_CHR_BANK0    = $2016 ; 2 KiB CHR bank 0 / R0; tile base with $201E b3 (R3, R13, R14)
VT_CHR_BANK1    = $2017 ; 2 KiB CHR bank 1 / R1 (R3, R13)
VT_CHR_OUTER    = $2018 ; VA18-VA20 outer CHR bank, BKPAGE, VRWB (R3, R13)
VT_CHR_MASK     = $201A ; CHR window size (b2-0) and fixed high bank bits (b7-3) (dump, R3, R13, R14)
VT_EXT_VID0     = $201C ; VT369 ext video control 0 (W; BG/sprite depth; VT02/03 lightgun 1 X R; R1, R3, R14)
VT_EXT_VID1     = $201D ; VT369 ext video control 1 (W; sprite size/count; VT02/03 lightgun 1 Y R; R1, R3, R14)
VT_EXT_VID2     = $201E ; VT369 ext video control 2 (W; b3 extended, b2 sprites, b0 tile bases; R1, R14)
VT_EXT_VID3     = $201F ; ext video control 3 ($07 or $00; R16, R19-R21; R: screen type; VT02/03 gun 2 Y; R1, R3)
VT_TILE_BASE0   = $2020 ; VT369 BG tile base low, 8 KiB units (needs $201E b0; bank_7f, R1, R14)
VT_TILE_BASE1   = $2021 ; VT369 BG tile base high (bank_7f, R1, R14)
VT_TILE_BASE2   = $2022 ; VT369 sprite tile base low, 8 KiB units (R1, R14, R19-R21)
VT_TILE_BASE3   = $2023 ; VT369 sprite tile base high (R1, R14, R19-R21)
VT_PPU_2024     = $2024 ; extended PPU control 2024 ($00/$01, b1; R19-R21; lightgun 1 Y in R1; role unknown)
VT_PPU_SYNC     = $2030 ; PPU scanline/status polled before SD DMA (observed in dump)
VT_NT_FORMAT    = $2050 ; nametable entry format (b0 = 16-bit little-endian tile numbers; R14, R20)
VT_SPR_TILE_SRC = $2051 ; sprite tile source ($01 = NTRAM in loader 4bpp UI; inferred from dump)
