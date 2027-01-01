; Test 2: $4119 region flags, $411C CPU5M speed, and $4112/$411C b6 $6000 ROM.

.include "tester.inc"

.segment "BSS"
cpu_region:     .res 1          ; VT_REGION_STAT ($4119)
cpu_cnt_1x:     .res 2          ; 1-frame loop count at $411C=$21
cpu_cnt_5m:     .res 2          ; 1-frame loop count at $411C=$A1
cpu_ratio:      .res 1          ; integer floor(5m / 1x)
cpu_wram_pre:   .res 4          ; WRAM $6000 readback before $411C b6
cpu_rom_b04:    .res 4          ; $6000 readback with $4112=$04, $411C=$61
cpu_rom_b05:    .res 4          ; $6000 readback with $4112=$05, $411C=$61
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

    ; Compute rough integer ratio = cpu_cnt_5m / cpu_cnt_1x (capped at 9).
    jsr compute_speed_ratio
    lda cpu_ratio
    cmp #2
    bcc @no_5m
    lda #1
    jmp @set_5m
@no_5m:
    lda #0
@set_5m:
    sta cpu_5m_ok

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

    ; Probe $4112 = $04 (PRG bank 4: "BNK4")
    lda #BANK_PRG0
    jsr RAM_STUB
    ldx #0
@cp_b04:
    lda RAM_STUB+$40,x
    sta cpu_rom_b04,x
    inx
    cpx #4
    bne @cp_b04

    ; Probe $4112 = $05 (PRG bank 5: "BNK5")
    lda #BANK_PRG1
    jsr RAM_STUB
    ldx #0
@cp_b05:
    lda RAM_STUB+$40,x
    sta cpu_rom_b05,x
    inx
    cpx #4
    bne @cp_b05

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

    ; Mark $6000 ROM switch OK only if both banks returned their own signature.
    lda #0
    sta cpu_6000_ok
    ldx #0
@chk_6k:
    lda cpu_rom_b04,x
    cmp sig_b04,x
    bne @status
    lda cpu_rom_b05,x
    cmp sig_b05,x
    bne @status
    inx
    cpx #4
    bne @chk_6k
    lda #1
    sta cpu_6000_ok

    ; Missing $6000 ROM is a finding, not an error: only R1 and R14 describe it.
@status:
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

; Repeated-subtraction floor(cpu_cnt_5m / cpu_cnt_1x), capped at 9.
.proc compute_speed_ratio
    lda #0
    sta cpu_ratio
    lda cpu_cnt_1x+0
    ora cpu_cnt_1x+1
    beq @done
    lda cpu_cnt_5m+0
    sta tmp0
    lda cpu_cnt_5m+1
    sta tmp1
@sub:
    sec
    lda tmp0
    sbc cpu_cnt_1x+0
    sta tmp0
    lda tmp1
    sbc cpu_cnt_1x+1
    sta tmp1
    bcc @done
    inc cpu_ratio
    lda cpu_ratio
    cmp #9
    bcc @sub
@done:
    rts
.endproc

; Relocatable stub copied to RAM_STUB ($0400).
; Input: A = bank number for VT_BANK6000 ($4112).
; Reads 4 bytes from $6000-$6003 into RAM_STUB+$40..$43, restores $411C=$21.
bank6000_stub:
    sta VT_BANK6000
    lda #(VT_CPU_NES | VT_CPU_ROM6000) ; $61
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
    PRINT_HEX4_AT 16, 3, str_wpre, cpu_wram_pre
    PRINT_HEX4_AT 17, 3, str_b04, cpu_rom_b04
    PRINT_HEX4_AT 18, 3, str_b05, cpu_rom_b05
    PRINT_HEX4_AT 19, 3, str_wpst, cpu_wram_post
    PRINT_STR 20, 3, str_sig_hint

    PRINT_STR 23, 2, str_cpu_rule
    PRINT_STR 24, 2, str_cpu_keys
    jmp ppu_on
.endproc

.segment "TEST_RODATA"
sig_wram:      .byte "WRAM"
sig_b04:       .byte "BNK4"          ; PRG0_SIG in main.s
sig_b05:       .byte "BNK5"          ; PRG1_SIG in main.s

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
str_b04:       .asciiz "BANK $04 : "
str_b05:       .asciiz "BANK $05 : "
str_wpst:      .asciiz "WRAM POST: "
str_sig_hint:  .asciiz "(WRAM=5752414D BNK4=424E4B34)"
str_cpu_keys:  .asciiz "A:RE-RUN   B:MENU"
