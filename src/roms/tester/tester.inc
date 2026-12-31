; Shared equates, zero-page/RAM symbols, and cross-module declarations
; for the A6Plus VT369 interactive feature tester ROM.

.include "ppu.inc"
.include "apu.inc"
.include "mmc3.inc"
.include "vt_ppu.inc"
.include "vt_sys.inc"
.include "vt_spu.inc"
.include "console.inc"

; Fixed page-aligned RAM areas (cleared on boot in main.s)
OAM_BUF      = $0200            ; $0200-$03FF: 512-byte OAM shadow (low + high)
RAM_STUB     = $0400            ; $0400-$047F: relocatable RAM stub buffer
DMA_BUF      = $0500            ; $0500-$05FF: 256-byte DMA source buffer

; VT03 2nd APU candidate ports (unconfirmed/removed on VT369; R3)
VT_APU2_SQ1_VOL = $4020
VT_APU2_SQ1_SWP = $4021
VT_APU2_SQ1_LO  = $4022
VT_APU2_SQ1_HI  = $4023
VT_APU2_SQ2_VOL = $4024         ; overlaps VT_DMA_SRC_LO
VT_APU2_SQ2_SWP = $4025
VT_APU2_SQ2_LO  = $4026
VT_APU2_SQ2_HI  = $4027
VT_APU2_STATUS  = $4035

; Diagnostic status codes (test_status[0..3])
STAT_NONE    = 0                ; [--] not run yet
STAT_OK      = 1                ; [OK] passed
STAT_ERR     = 2                ; [ER] failed or unsupported

; Test count on main menu
TEST_COUNT   = 8

; 8 KiB OneBus banks of this ROM, relative to VT_BASE (onebus.cfg)
BANK_CHR_4BPP = 1
BANK_CHR_8BPP = 2
BANK_CHR_SPR  = 3
BANK_PRG0     = 4               ; "BNK4" signature
BANK_PRG1     = 5               ; "BNK5" signature

; Custom 2bpp pattern tile indices in CHR0 ($0600-$065F; 4bpp copies at $0C00)
TILE_SOLID0  = $60              ; solid color 0
TILE_SOLID1  = $61              ; solid color 1
TILE_SOLID2  = $62              ; solid color 2
TILE_SOLID3  = $63              ; solid color 3
TILE_BARS    = $64              ; 4-color horizontal bars
TILE_FRAME   = $65              ; bordered test tile

; Zero page (defined in main.s)
.globalzp sel_idx, nmi_tick, sub_mode, aux_flag
.globalzp cnt_lo, cnt_hi, spu_ctrl_idx, spu_411e_idx

; Shared BSS (defined in main.s)
.global test_status

; Main menu & state helpers (main.s)
.global restore_safe_state, load_std_palette, load_split_palette, clear_oam_buf
.global print_hex16, print_pass_fail, wait_b_or_a

; Diagnostic tests 1-4 (have both auto-run probe and interactive screen)
.global probe_mirrors, run_test_mirrors
.global probe_cpu, run_test_cpu
.global probe_alu, run_test_alu
.global probe_dma, run_test_dma

; Shared extended-video setup (test_gfx.s)
.global set_ext_bg

; Interactive tests 5-8
.global run_test_gfx
.global run_test_spr
.global run_test_audio
.global run_test_spu

.macro PRINT_HEX4_AT row, col, label, buf
    PRINT_STR row, col, label
    SET_PTR buf
    jsr print_4raw
.endmacro
