; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_SYS_INC__
__VT_SYS_INC__ = 1

; ===== hwref/regs/vt_sys.toml =====
; VT36x CPU clock/mode, region, AV/backlight, OTP/trim, boot strap, and SPU reset.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- Registers ---
VT_SPU_2102     = $2102 ; main-CPU port, $04 written before SPU uploads (R19-R22; role unknown)
VT_REGION_STAT  = $4119 ; RS232 flags + NTSC/PAL (b3) + 60/50 Hz (b4) (flash games; R1, R3, R13; 0 in R14)
VT_CPU_CTRL     = $411C ; CPU5M (b7), $6000 ROM (b6), EXT2421EN (b5), mode (b0) (R1, R13)
VT_XIP_BUS_CTRL = $411F ; VT369 bus/SPI XIP control (b4 XIP, b0 CPU clock x2; observed in ROM, R14)
VT_AV_CTRL      = $4120 ; VT369 video/AV-out routing (b4 toggled on AV-detect; dump)
VT_VID_4121     = $4121 ; video/clock control 4121 (observed in dump)
VT_OTP_DATA     = $4125 ; VT369 control/OTP readback (b7 eFuse data; observed in ROM)
VT_TRIM_LO      = $4126 ; OTP/eFuse trim target (4 bits from mask ROM; observed)
VT_OTP_ADDR_LO  = $4127 ; OTP/eFuse bit select low (observed in mask ROM)
VT_OTP_ADDR_HI  = $4128 ; OTP/eFuse bit select high (observed in mask ROM)
VT_OTP_CFG      = $4129 ; OTP/eFuse config ($20; observed in mask ROM)
VT_OTP_STROBE   = $412A ; OTP/eFuse read strobe ($18/$1C/$10; observed in mask ROM)
VT_BOOT_STRAP   = $412F ; boot strap status (bit 4 bypasses mask ROM init; observed)
VT_SPU_CTRL     = $4162 ; VT369 sound CPU control/reset ($0D runs from reset, others stop; R1, R14)
VT_SYS_4165     = $4165 ; audio output control candidate ($20 R16, $42 R18, $0D R19; R1)
VT_SYS_4167     = $4167 ; written $0C with extended video (R19, R20; role unknown)
VT_ROM_CRYPT    = $4169 ; VT369 internal ROM / opcode encryption (b0 = 1 plain opcodes, R14; $01 cold boot; R1)
VT_SYS_4175     = $4175 ; b4 set at boot (R18; role unknown)
VT_SYS_4177     = $4177 ; b2-0 set to 101 at boot (R18; role unknown)
VT_TRIM_HI      = $4178 ; OTP/eFuse trim target (6 bits from mask ROM; observed)
VT_SYS_41B3     = $41B3 ; VT36x misc I/O 41B3, field b4-0 ($08 in R16; volume candidate from R21; R1)
VT_SYS_41B4     = $41B4 ; VT36x misc I/O 41B4, field b4-0 ($08 in R16; volume candidate from R21; R1)
VT_BL_CTRL      = $41BA ; LCD backlight / power GPIO bit 0 (R1, R16); b2-0 set together in R18, R21
VT_SYS_41C9     = $41C9 ; VT36x control 41C9, field b4-0 cleared at boot (R16, R18; role unknown)
VT_BOOT_41CE    = $41CE ; cleared ($00) on mask ROM cold reset (observed in ROM)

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
VT_XIP_BUS_CPU2X = %00000001 ; bit 0: CPU clock x2 vs. PPU/APU (R14); set for ROM sprites in R20, but hangs the A6Plus board (R27)
VT_XIP_BUS_BIT1  = %00000010 ; bit 1: set at SPI NOR handoff; clearing it changed nothing (R27; role unknown)
VT_XIP_BUS_EN    = %00010000 ; bit 4: XIP on; cleared around manual SPI (ram_0800)

; --- VT_BOOT_STRAP ($412F) ---
VT_BOOT_BYPASS = %00010000 ; bypass mask ROM init and jump straight to NOR

; --- VT_SPU_CTRL ($4162) ---
VT_SPU_RUN        = $0D ; release reset; R14 restarts at VT_SPU_VEC_RESET
VT_SPU_HOLD_RESET = $00 ; hold SPU in reset (written by stock firmware)

.endif
