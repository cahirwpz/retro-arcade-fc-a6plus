; Generated from hwref/regs/vt_banking.toml by tools/hwref.py — do not edit.
; VT02+/VT36x OneBus PRG banking, scanline IRQ, mirroring, and outer-base definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

.ifndef __VT_BANKING_INC__
__VT_BANKING_INC__ = 1

.include "regs/vt_banking.inc"

; --- VT_BANK_MODE ($4105) ---
; Forwarded from MMC3 $8000 when VT_PRG_CTRL bit 3 = 0.
VT_BANK_VDEC     = %10000000 ; COMR7: swap CHR $0000 and $1000 halves
VT_BANK_PDEC     = %01000000 ; COMR6: swap the $8000 and $C000 PRG slots
VT_BANK_CHRRAM   = %00100000 ; use internal NTRAM as CHR-RAM (R3, R13 unconfirmed)
VT_BANK_PTR_MASK = %00000111 ; register that MMC3 $8001 writes go to

; --- VT_MIRROR ($4106) ---
VT_MIRROR_V     = %00000000 ; vertical mirroring / horizontal scroll
VT_MIRROR_H     = %00000001 ; horizontal mirroring / vertical scroll
VT_MIRROR_1PAGE = %00000010 ; single-screen mode (b0 picks page in R13; page 0 in R14)

; --- VT_PRG_CTRL ($410B) ---
VT_PRG_512K      = %00000000 ; 512 KiB window (8 KiB banks via $4107-$410A)
VT_PRG_256K      = %00000001 ; 256 KiB window
VT_PRG_128K      = %00000010 ; 128 KiB window
VT_PRG_64K       = %00000011 ; 64 KiB window
VT_PRG_32K       = %00000100 ; 32 KiB window (MMC3 staging mode)
VT_PRG_16K       = %00000101 ; 16 KiB window
VT_PRG_8K        = %00000110 ; 8 KiB window (R14)
VT_PRG_2M        = %00000111 ; 2 MiB window (R14)
VT_PRG_XRWB      = %00001000 ; bit 3: 0=MMC3 write fwd on, 1=XRWB writes (1 for $6000 ROM in R19-R22)
VT_PRG_TRISTATE  = %00010000 ; bit 4: tri-state external bus
VT_PRG_RS232_EN  = %00100000 ; bit 5: legacy RS232 enable
VT_PRG_PQ2EN     = %01000000 ; bit 6: enable $4109 (PQ2) register
VT_PRG_IRQ_HSYNC = %10000000 ; bit 7: scanline IRQ clock (0=A12, 1=HSYNC)

; --- VT_MAPPER_CTRL ($411D) ---
VT_MAPPER_CHRRAM = %00000100 ; bit 2: CHR-RAM instead of CHR-ROM

.endif
