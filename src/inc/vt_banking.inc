; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_BANKING_INC__
__VT_BANKING_INC__ = 1

; ===== hwref/regs/vt_banking.toml =====
; VT02+/VT36x OneBus PRG banking, scanline IRQ, mirroring, and outer-base definitions.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- Registers ---
VT_BANK_OUTER   = $4100 ; PQ7/outer PRG (b7-4) and CHR (b3-0) bank base (R3, R13)
VT_IRQ_LATCH    = $4101 ; OneBus scanline IRQ latch; N fires after N + 1 lines (R3, R13, R19)
VT_IRQ_RELOAD   = $4102 ; OneBus scanline IRQ reload and start (R3, R13)
VT_IRQ_DISABLE  = $4103 ; OneBus scanline IRQ disable / ack (R3, R13)
VT_IRQ_ENABLE   = $4104 ; OneBus scanline IRQ enable (R3, R13)
VT_BANK_MODE    = $4105 ; MMC3 $8000 image: CHR/PRG swap, CHR-RAM, pointer (R3, R13, R14)
VT_MIRROR       = $4106 ; nametable mirroring (b0 H/V, b1 one-page; R3, R13)
VT_PRG_BANK0    = $4107 ; PQ0 $8000-$9FFF 8 KiB PRG bank (R3, R13)
VT_PRG_BANK1    = $4108 ; PQ1 $A000-$BFFF 8 KiB PRG bank (R3, R13)
VT_PRG_BANK2    = $4109 ; PQ2 $C000-$DFFF 8 KiB PRG bank ($FE unless $410B b6 = 1; R3, R13, R14)
VT_PRG_BANK3    = $410A ; PQ3 bank bits above the $410B window, all slots ($E000 = last bank; R14)
VT_PRG_CTRL     = $410B ; PRG size (b2-0), XRWB (b3), PQ2EN (b6), HSYNC IRQ (b7) (R3, R13)
VT_BANK6000     = $4112 ; $6000-$7FFF 8 KiB ROM bank, windowed by $410B (R1, R14, R19-R22)
VT_MAPPER_CTRL  = $411D ; CHR-RAM (b2; R1, R14), mapper mode (b1-0; R14 on VT32)
VT_EXT_ROM_BANK = $411E ; VT369 external ROM outer bank, 32 MiB units (R1, R14); $01 and $80 did nothing in R27
VT_BASE_LO      = $4160 ; VT368/369 additive 8 KiB outer bank low (observed on hw; R1, R3)
VT_BASE_HI      = $4161 ; VT368/369 additive 8 KiB outer bank hi, b3-0 only in R14 (observed on hw; R1, R3)

; --- VT_BANK_MODE ($4105) ---
; Forwarded from MMC3 $8000 when VT_PRG_CTRL bit 3 = 0, except VT_BANK_CHRRAM, which keeps its value (R27).
VT_BANK_VDEC     = %10000000 ; COMR7: swap CHR $0000 and $1000 halves
VT_BANK_PDEC     = %01000000 ; COMR6: swap the $8000 and $C000 PRG slots
VT_BANK_CHRRAM   = %00100000 ; VT_WRAM instead of ROM at PPU $0000-$1FFF (R27); R3 and R13 say NTRAM
VT_BANK_PTR_MASK = %00000111 ; register that MMC3 $8001 writes go to

; --- VT_MIRROR ($4106) ---
VT_MIRROR_V     = %00000000 ; vertical mirroring / horizontal scroll
VT_MIRROR_H     = %00000001 ; horizontal mirroring / vertical scroll
VT_MIRROR_1PAGE = %00000010 ; single-screen mode (b0 picks page in R13; page 0 in R14); no effect in R27

; --- VT_PRG_CTRL ($410B) ---
VT_PRG_512K      = %00000000 ; 512 KiB window (8 KiB banks via $4107-$410A)
VT_PRG_256K      = %00000001 ; 256 KiB window
VT_PRG_128K      = %00000010 ; 128 KiB window
VT_PRG_64K       = %00000011 ; 64 KiB window
VT_PRG_32K       = %00000100 ; 32 KiB window (MMC3 staging mode)
VT_PRG_16K       = %00000101 ; 16 KiB window
VT_PRG_8K        = %00000110 ; 8 KiB window (R14)
VT_PRG_2M        = %00000111 ; 2 MiB window (R14)
VT_PRG_XRWB      = %00001000 ; bit 3: 0=MMC3 write fwd on, 1=XRWB writes (set in R19-R22)
VT_PRG_TRISTATE  = %00010000 ; bit 4: tri-state external bus
VT_PRG_RS232_EN  = %00100000 ; bit 5: legacy RS232 enable
VT_PRG_PQ2EN     = %01000000 ; bit 6: enable $4109 (PQ2) register
VT_PRG_IRQ_HSYNC = %10000000 ; bit 7: scanline IRQ clock (0=A12, 1=HSYNC); same counts in R27, even with one pattern table

; --- VT_MAPPER_CTRL ($411D) ---
VT_MAPPER_CHRRAM = %00000100 ; bit 2: CHR-RAM instead of CHR-ROM; hangs the A6Plus when set from flash code (R27)

.endif
