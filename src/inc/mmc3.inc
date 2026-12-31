; MMC3 (NES mapper 4) compatibility write ports and bit definitions (R10).
; Excluded from src/inc/regs/ because $8000-$FFFF overlap PRG ROM in da65.
; On VT02+/VT369, writes forward to $4101-$4108 and $2012-$2017 when
; VT_PRG_CTRL bit 3 = 0, except $A001, which has no effect there (R14).

; --- MMC3 write ports ($8000-$E001) ---
MMC3_BANK_SEL   = $8000         ; bank register select (b2-0) + PRG/CHR mode
MMC3_BANK_DATA  = $8001         ; bank register data for selected slot
MMC3_MIRROR     = $A000         ; nametable mirroring (0=vertical, 1=horizontal)
MMC3_WRAM_CTRL  = $A001         ; PRG RAM enable and write protect
MMC3_IRQ_LATCH  = $C000         ; scanline IRQ counter reload value
MMC3_IRQ_RELOAD = $C001         ; scanline IRQ counter reload trigger
MMC3_IRQ_DIS    = $E000         ; scanline IRQ disable and acknowledge
MMC3_IRQ_EN     = $E001         ; scanline IRQ enable

; --- MMC3_BANK_SEL ($8000) bits & target registers ---
MMC3_CHR_INV    = %10000000     ; swap 2x2K / 4x1K CHR regions ($0000 <-> $1000)
MMC3_PRG_SWAP   = %01000000     ; swap $8000 and $C000 PRG slots (R6 <-> -2)
MMC3_REG_CHR0   = %00000000     ; R0: 2 KiB CHR bank at $0000 (or $1000)
MMC3_REG_CHR1   = %00000001     ; R1: 2 KiB CHR bank at $0800 (or $1800)
MMC3_REG_CHR2   = %00000010     ; R2: 1 KiB CHR bank at $1000 (or $0000)
MMC3_REG_CHR3   = %00000011     ; R3: 1 KiB CHR bank at $1400 (or $0400)
MMC3_REG_CHR4   = %00000100     ; R4: 1 KiB CHR bank at $1800 (or $0800)
MMC3_REG_CHR5   = %00000101     ; R5: 1 KiB CHR bank at $1C00 (or $0C00)
MMC3_REG_PRG0   = %00000110     ; R6: 8 KiB PRG bank at $8000 (or $C000)
MMC3_REG_PRG1   = %00000111     ; R7: 8 KiB PRG bank at $A000

; --- MMC3_MIRROR ($A000) bits ---
MMC3_MIRROR_V   = %00000000     ; vertical mirroring
MMC3_MIRROR_H   = %00000001     ; horizontal mirroring

; --- MMC3_WRAM_CTRL ($A001) bits ---
MMC3_WRAM_EN    = %10000000     ; enable $6000-$7FFF WRAM
MMC3_WRAM_RO    = %01000000     ; write-protect $6000-$7FFF WRAM
