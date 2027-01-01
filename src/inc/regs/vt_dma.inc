; Generated from hwref/regs/vt_dma.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT02+/VT36x extended OAM and bulk VRAM DMA addresses ($4024, $4034, $412D, $4201).

VT_DMA_SRC_LO = $4024 ; VT36x DMA source low byte (write after $4034, which reloads it; R1, R14)
VT_DMA_CTRL   = $4034 ; VT02+/VT36x DMA target (b0), length (b3-1), source b7-4 (dump, R1, R3, R13, R14)
VT_DMA_EXT    = $412D ; VT36x DMA extension control ($03 R19-R21, $02 R16, $00 off; $00 zeroes $4024 in R14)
VT_SPR_DMA_HI = $4201 ; VT369 512-byte OAM DMA page (R1, R14); source high byte on a VT389 (vt389, R21)
