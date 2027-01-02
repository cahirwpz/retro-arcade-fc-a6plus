; Test 2: $4119 region flags, $411C CPU5M speed, and $6000 ROM by $4112 and $411C b6
; for each pair of $411C b5 and $410B b3.

.include "tester.inc"

ROM_MODES    = 4                ; ways to enable the $6000 ROM window

.segment "BSS"
cpu_region:     .res 1          ; VT_REGION_STAT ($4119)
cpu_cnt_1x:     .res 2          ; 1-frame loop count at $411C=$21
cpu_cnt_5m:     .res 2          ; 1-frame loop count at $411C=$A1
cpu_ratio:      .res 1          ; 5m / 1x, rounded
cpu_wram_pre:   .res 4          ; WRAM $6000 readback before $411C b6
cpu_rom:        .res 16         ; $6000 readback with $4112=$04 in each mode
cpu_mode:       .res 1          ; index into rom_mode_ctrl and rom_mode_prg
cpu_wram_post:  .res 4          ; WRAM $6000 readback after restoring $21
cpu_wram_save:  .res 4          ; saved original WRAM bytes
cpu_5m_ok:      .res 1
cpu_6000_ok:    .res 1

.segment "TEST_CODE"

.proc probe_cpu
    ; --- 2A: Region status ($4119) ---
    lda VT_REGION_STAT
    sta cpu_region

    ; --- 2B: CPU5M ($411C bit 7) NMI-timed frame benchmark ---
    lda #VT_CPU_NES             ; $21 (1.79 MHz)
    sta VT_CPU_CTRL
    jsr measure_frame_loops
    lda cnt_lo
    sta cpu_cnt_1x+0
    lda cnt_hi
    sta cpu_cnt_1x+1

    lda #VT_CPU_FULL            ; $A1 (5.37 MHz)
    sta VT_CPU_CTRL
    jsr measure_frame_loops
    lda cnt_lo
    sta cpu_cnt_5m+0
    lda cnt_hi
    sta cpu_cnt_5m+1

    lda #VT_CPU_NES             ; restore 1.79 MHz immediately
    sta VT_CPU_CTRL

    jsr check_speedup

    ; --- 2C: $6000 WRAM vs ROM bank ($4112 + $411C bit 6) ---
    ; Ensure MMC3 WRAM is enabled and writable ($A001 = $80).
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL

    ldx #0
@save_wram:
    lda VT_WRAM,x
    sta cpu_wram_save,x
    lda sig_wram,x
    sta VT_WRAM,x
    inx
    cpx #4
    bne @save_wram

    ldx #0
@rd_pre:
    lda VT_WRAM,x
    sta cpu_wram_pre,x
    inx
    cpx #4
    bne @rd_pre

    ; Install relocatable RAM stub at RAM_STUB ($0400).
    ldx #0
@cp_stub:
    lda bank6000_stub,x
    sta RAM_STUB,x
    inx
    cpx #(bank6000_stub_end - bank6000_stub)
    bne @cp_stub

    ; Map banks 4 and 5 in each mode. The window exists if one mode shows both.
    lda #0
    sta cpu_6000_ok
    sta cpu_mode
@mode:
    lda #BANK_PRG0
    jsr read_bank6000
    lda cpu_mode
    asl a
    asl a
    tay
    ldx #0
@copy:
    lda RAM_STUB+$40,x
    sta cpu_rom,y
    iny
    inx
    cpx #4
    bne @copy
    ldx #(sig_b04 - sig_b04)
    jsr match_signature
    bne @next_mode
    lda #BANK_PRG1
    jsr read_bank6000
    ldx #(sig_b05 - sig_b04)
    jsr match_signature
    bne @next_mode
    lda #1
    sta cpu_6000_ok
@next_mode:
    inc cpu_mode
    lda cpu_mode
    cmp #ROM_MODES
    bne @mode

    ; Verify WRAM is back and restore original bytes.
    ldx #0
@rd_post:
    lda VT_WRAM,x
    sta cpu_wram_post,x
    lda cpu_wram_save,x
    sta VT_WRAM,x
    inx
    cpx #4
    bne @rd_post

    ; Missing $6000 ROM is a finding, not an error: only dumps use it (R19-R22).
    lda cpu_5m_ok
    beq @err
    lda #STAT_OK
    sta test_status+1
    rts
@err:
    lda #STAT_ERR
    sta test_status+1
    rts
.endproc

; Count iterations of a fixed loop between two NMI edges (1 frame).
.proc measure_frame_loops
    lda #0
    sta cnt_lo
    sta cnt_hi
    bit PPUSTATUS
    lda #CTRL_NMI
    sta PPUCTRL
    lda nmi_tick
@wait_edge1:
    cmp nmi_tick
    beq @wait_edge1
    lda nmi_tick
@count:
    inc cnt_lo
    bne @chk
    inc cnt_hi
@chk:
    cmp nmi_tick
    beq @count
    lda #0
    sta PPUCTRL
    rts
.endproc

; Set cpu_ratio, and cpu_5m_ok if 5m / 1x is between 2.75 and 3.25 (R27: 3.00).
.proc check_speedup
    ; ratio = floor((5m + 1x / 2) / 1x), capped at 9
    ldx #0
    stx cpu_ratio
    stx cpu_5m_ok
    lda cpu_cnt_1x+0
    ora cpu_cnt_1x+1
    beq @done
    lda cpu_cnt_1x+1
    lsr a
    sta tmp1
    lda cpu_cnt_1x+0
    ror a
    clc
    adc cpu_cnt_5m+0
    sta tmp0
    lda tmp1
    adc cpu_cnt_5m+1
    sta tmp1
@divide:
    sec
    lda tmp0
    sbc cpu_cnt_1x+0
    sta tmp0
    lda tmp1
    sbc cpu_cnt_1x+1
    sta tmp1
    bcc @rounded
    inc cpu_ratio
    lda cpu_ratio
    cmp #9
    bcc @divide
@rounded:

    ; tmp0/tmp1 = |5m - 3 * 1x|, which may be at most 1x / 4
    lda cpu_cnt_5m+0
    sta tmp0
    lda cpu_cnt_5m+1
    sta tmp1
    ldx #3
@subtract:
    sec
    lda tmp0
    sbc cpu_cnt_1x+0
    sta tmp0
    lda tmp1
    sbc cpu_cnt_1x+1
    sta tmp1
    dex
    bne @subtract
    lda tmp1
    bpl @scale
    sec
    lda #0
    sbc tmp0
    sta tmp0
    lda #0
    sbc tmp1
    sta tmp1
@scale:
    asl tmp0
    rol tmp1
    asl tmp0
    rol tmp1
    lda cpu_cnt_1x+0
    cmp tmp0
    lda cpu_cnt_1x+1
    sbc tmp1
    bcc @done
    inc cpu_5m_ok
@done:
    rts
.endproc

; Read 4 bytes at $6000 with bank A in mode cpu_mode, into RAM_STUB+$40.
.proc read_bank6000
    ldx cpu_mode
    ldy rom_mode_ctrl,x
    sty tmp0
    ldy rom_mode_prg,x
    sty tmp1
    jmp RAM_STUB
.endproc

; Compare RAM_STUB+$40 with the signature at sig_b04 + X. Z is set if equal.
.proc match_signature
    ldy #0
@loop:
    lda RAM_STUB+$40,y
    cmp sig_b04,x
    bne @done
    inx
    iny
    cpy #4
    bne @loop
@done:
    rts
.endproc

; Relocatable stub copied to RAM_STUB ($0400).
; Input: A = VT_BANK6000, tmp0 = VT_CPU_CTRL, tmp1 = VT_PRG_CTRL.
; Reads 4 bytes from $6000-$6003 into RAM_STUB+$40..$43, restores $411C=$21, $410B=$03.
bank6000_stub:
    sta VT_BANK6000
    lda tmp1
    sta VT_PRG_CTRL
    lda tmp0
    sta VT_CPU_CTRL
    ldx #0
@rd:
    lda VT_WRAM,x
    sta RAM_STUB+$40,x
    inx
    cpx #4
    bne @rd
    lda #VT_CPU_NES             ; $21
    sta VT_CPU_CTRL
    lda #VT_PRG_64K
    sta VT_PRG_CTRL
    rts
bank6000_stub_end:

.proc run_test_cpu
@rerun:
    jsr ppu_off
    jsr probe_cpu
    jsr draw_cpu_page
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.proc draw_cpu_page
    jsr clear_screen
    PRINT_STR 2, 2, str_cpu_title
    PRINT_STR 3, 2, str_cpu_rule

    ; Region $4119
    PRINT_STR 5, 2, str_reg_lbl
    lda cpu_region
    jsr print_hex
    lda #' '
    jsr putc
    lda cpu_region
    and #VT_REGION_PAL
    bne @pal
    PUTS_ADDR str_ntsc
    jmp @hz
@pal:
    PUTS_ADDR str_pal
@hz:
    lda cpu_region
    and #VT_REGION_50HZ
    bne @hz50
    PUTS_ADDR str_60hz
    jmp @clk
@hz50:
    PUTS_ADDR str_50hz

@clk:
    ; CPU5M benchmark
    PRINT_STR 8, 2, str_clk_hdr
    lda cpu_5m_ok
    jsr print_pass_fail
    PRINT_STR 10, 3, str_1x
    lda cpu_cnt_1x+1
    ldx cpu_cnt_1x+0
    jsr print_hex16
    PRINT_STR 11, 3, str_5m
    lda cpu_cnt_5m+1
    ldx cpu_cnt_5m+0
    jsr print_hex16
    PUTS_ADDR str_rat
    lda cpu_ratio
    clc
    adc #'0'
    jsr putc
    lda #'X'
    jsr putc

    ; $6000 WRAM vs ROM
    PRINT_STR 14, 2, str_6k_hdr
    lda cpu_6000_ok
    beq @absent
    PUTS_ADDR str_6k_yes
    jmp @bytes
@absent:
    PUTS_ADDR str_6k_no
@bytes:
    PRINT_HEX4_AT 15, 3, str_wpre, cpu_wram_pre
    PRINT_HEX4_AT 16, 3, str_m61_03, cpu_rom+0
    PRINT_HEX4_AT 17, 3, str_m61_0b, cpu_rom+4
    PRINT_HEX4_AT 18, 3, str_m41_03, cpu_rom+8
    PRINT_HEX4_AT 19, 3, str_m41_0b, cpu_rom+12
    PRINT_HEX4_AT 20, 3, str_wpst, cpu_wram_post
    PRINT_STR 21, 3, str_sig_hint

    PRINT_STR 23, 2, str_cpu_rule
    PRINT_STR 24, 2, str_cpu_keys
    jmp ppu_on
.endproc

.segment "TEST_RODATA"
sig_wram:      .byte "WRAM"
sig_b04:       .byte "BNK4"          ; PRG0_SIG in main.s
sig_b05:       .byte "BNK5"          ; PRG1_SIG in main.s

; VT_CPU_CTRL ($411C) and VT_PRG_CTRL ($410B) of each $6000 ROM mode: all pairs of
; VT_CPU_EXT2421 and VT_PRG_XRWB. Games use the last one (R19-R22).
rom_mode_ctrl: .byte $61, $61, $41, $41
rom_mode_prg:  .byte VT_PRG_64K, VT_PRG_64K | VT_PRG_XRWB
               .byte VT_PRG_64K, VT_PRG_64K | VT_PRG_XRWB

str_cpu_title: .asciiz "TEST 2: CPU 5M/$6000/$4119"
str_cpu_rule:  .asciiz "----------------------------"
str_reg_lbl:   .asciiz "REGION $4119: $"
str_ntsc:      .asciiz "NTSC "
str_pal:       .asciiz "PAL  "
str_60hz:      .asciiz "60HZ"
str_50hz:      .asciiz "50HZ"
str_clk_hdr:   .asciiz "CPU5M ($411C B7) : "
str_1x:        .asciiz "$21 (1X) LOOPS: "
str_5m:        .asciiz "$A1 (5M) LOOPS: "
str_rat:       .asciiz "  ~"
str_6k_hdr:    .asciiz "$6000 ROM ($4112): "
str_6k_yes:    .asciiz "PRESENT"
str_6k_no:     .asciiz "ABSENT"
str_wpre:      .asciiz "WRAM PRE : "
str_m61_03:    .asciiz "$61 $03  : "
str_m61_0b:    .asciiz "$61 $0B  : "
str_m41_03:    .asciiz "$41 $03  : "
str_m41_0b:    .asciiz "$41 $0B  : "
str_wpst:      .asciiz "WRAM POST: "
str_sig_hint:  .asciiz "(RAM=57524.. ROM=424E4B34)"
str_cpu_keys:  .asciiz "A:RE-RUN   B:MENU"
