; Generated from hwref/regs/vt_sys.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT36x system, CPU mode, OTP/trim, boot, and SPU reset addresses ($4119-$41CE).
; External references (R1 MAME, R3 NESdev, R13 VRT VT18, R14 NRS) live in docs/references.md.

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
