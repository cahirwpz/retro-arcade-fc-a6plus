; Generated from hwref/regs/vt_sys.toml by tools/hwref.py — do not edit.
; VT36x CPU clock/mode, region, AV/backlight, OTP/trim, boot strap, and SPU reset.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

.ifndef __VT_SYS_INC__
__VT_SYS_INC__ = 1

.include "regs/vt_sys.inc"

; --- VT_REGION_STAT ($4119) ---
VT_REGION_PAL  = %00001000 ; bit 3 XPORN (0=NTSC, 1=PAL)
VT_REGION_50HZ = %00010000 ; bit 4 XF5OR6 (0=60 Hz, 1=50 Hz)

; --- VT_CPU_CTRL ($411C) ---
VT_CPU_5MHZ    = %10000000                                    ; bit 7: 5.37 MHz CPU (3x on the console) + new DMA (R1, R13; set on boot/SD)
VT_CPU_ROM6000 = %01000000                                    ; bit 6: map $4112 ROM at $6000-$7FFF (R1, R14, R19-R22; no effect in test 2)
VT_CPU_EXT2421 = %00100000                                    ; bit 5: EXT2421EN OA24-OA21 / ext I/O (R13); 0 for $6000 ROM (R19-R22); IRQ delay in R14
VT_CPU_SLEEP   = %00001000                                    ; bit 3: whole-chip sleep mode (R13 unconfirmed)
VT_CPU_POWOFF  = %00000100                                    ; bit 2: power control (R13); cleared to switch off in R21
VT_CPU_EXT_EN  = %00000001                                    ; bit 0: set in $A1/$21 on VT369 (IRQVS on VT18)
VT_CPU_FULL    = VT_CPU_5MHZ | VT_CPU_EXT2421 | VT_CPU_EXT_EN ; $A1
VT_CPU_NES     = VT_CPU_EXT2421 | VT_CPU_EXT_EN               ; $21

; --- VT_XIP_BUS_CTRL ($411F) ---
; Stock launch value is $12.
VT_XIP_BUS_CPU2X = %00000001 ; bit 0: CPU clock x2 vs. PPU/APU (R14; dump clears it)
VT_XIP_BUS_BIT1  = %00000010 ; bit 1: set at SPI NOR handoff (role unknown)
VT_XIP_BUS_EN    = %00010000 ; bit 4: XIP on; cleared around manual SPI (ram_0800)

; --- VT_BOOT_STRAP ($412F) ---
VT_BOOT_BYPASS = %00010000 ; bypass mask ROM init and jump straight to NOR

; --- VT_SPU_CTRL ($4162) ---
VT_SPU_RUN        = $0D ; release reset; R14 restarts at VT_SPU_VEC_RESET
VT_SPU_HOLD_RESET = $00 ; hold SPU in reset (written by stock firmware)

.endif
