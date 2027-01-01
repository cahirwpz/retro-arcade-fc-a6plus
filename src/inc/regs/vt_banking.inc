; Generated from hwref/regs/vt_banking.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT02+/VT36x OneBus PRG banking, IRQ, mirroring, and outer-base addresses ($4100-$4161).
; External references (R1 MAME, R3 NESdev, R13 VRT VT18, R14 NRS) live in docs/references.md.

VT_BANK_OUTER   = $4100 ; PQ7/outer PRG (b7-4) and CHR (b3-0) bank base (R3, R13)
VT_IRQ_LATCH    = $4101 ; OneBus scanline IRQ latch; N fires after N + 1 lines (R3, R13, R19)
VT_IRQ_RELOAD   = $4102 ; OneBus scanline IRQ reload and start (R3, R13)
VT_IRQ_DISABLE  = $4103 ; OneBus scanline IRQ disable / ack (R3, R13)
VT_IRQ_ENABLE   = $4104 ; OneBus scanline IRQ enable (R3, R13)
VT_BANK_MODE    = $4105 ; MMC3 $8000 image: CHR/PRG swap, NTRAM-as-CHR-RAM, pointer (R3, R13, R14)
VT_MIRROR       = $4106 ; nametable mirroring (b0 H/V, b1 one-page; R3, R13)
VT_PRG_BANK0    = $4107 ; PQ0 $8000-$9FFF 8 KiB PRG bank (R3, R13)
VT_PRG_BANK1    = $4108 ; PQ1 $A000-$BFFF 8 KiB PRG bank (R3, R13)
VT_PRG_BANK2    = $4109 ; PQ2 $C000-$DFFF 8 KiB PRG bank ($FE unless $410B b6 = 1; R3, R13, R14)
VT_PRG_BANK3    = $410A ; PQ3 bank bits above the $410B window, all slots ($E000 = last bank; R14)
VT_PRG_CTRL     = $410B ; PRG size (b2-0), XRWB (b3), PQ2EN (b6), HSYNC IRQ (b7) (R3, R13)
VT_BANK6000     = $4112 ; $6000-$7FFF 8 KiB ROM bank, windowed by $410B (R1, R14, R19-R22; no effect in test 2)
VT_MAPPER_CTRL  = $411D ; CHR-RAM (b2; R1, R14), mapper mode (b1-0; R14 on VT32)
VT_EXT_ROM_BANK = $411E ; VT369 external ROM outer bank, 32 MiB units (R1, R14, unconfirmed)
VT_BASE_LO      = $4160 ; VT368/369 additive 8 KiB outer bank low (observed on hw; R1, R3)
VT_BASE_HI      = $4161 ; VT368/369 additive 8 KiB outer bank hi, b3-0 only in R14 (observed on hw; R1, R3)
