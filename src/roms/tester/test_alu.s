; Test 3: VT369 hardware ALU ($4130-$413D) 16x16 multiply and 32/16 divide.
; The busy flag, division by zero and the result mirror do not affect the badge.

.include "tester.inc"

.segment "BSS"
alu_m1:         .res 4          ; $1234 * $5678 = $06260060
alu_m2:         .res 4          ; $FFFF * $FFFF = $FFFE0001
alu_dq:         .res 4          ; $00123456 / $0123 = $00001003
alu_dr:         .res 2          ; remainder = $00ED
alu_stat:       .res 3          ; $4136 status after each op
alu_ok_bits:    .res 1          ; bit0=m1, bit1=m2, bit2=div
alu_busy:       .res 4          ; first $4136 read: mul, div at 1.8 MHz, then 5.4 MHz
alu_div0:       .res 6          ; $4130-$4135 after $00123456 / 0
alu_mirror:     .res 6          ; $4138-$413D at the same time

.segment "TEST_CODE"

; Wait until $4136 reads zero or 255 polls pass; return the last status in A.
; R14 models $4136 as a busy countdown (16 mul, 32 div); R1 always returns zero.
.proc alu_wait
    ldy #$FF
@poll:
    lda VT_ALU_DIV_LO
    beq @done
    dey
    bne @poll
@done:
    rts
.endproc

.proc probe_alu
    lda #0
    sta alu_ok_bits

    ; --- Case 1: $1234 * $5678 = $06260060 ---
    lda #$34
    sta VT_ALU_OP0
    lda #$12
    sta VT_ALU_OP1
    lda #$00
    sta VT_ALU_OP2
    sta VT_ALU_OP3
    lda #$78
    sta VT_ALU_MUL_LO
    lda #$56
    sta VT_ALU_MUL_HI           ; triggers 16x16 mul
    jsr alu_wait
    sta alu_stat+0
    ldx #0
@r1:
    lda VT_ALU_OP0,x
    sta alu_m1,x
    inx
    cpx #4
    bne @r1

    ; --- Case 2: $FFFF * $FFFF = $FFFE0001 ---
    lda #$FF
    sta VT_ALU_OP0
    sta VT_ALU_OP1
    lda #$00
    sta VT_ALU_OP2
    sta VT_ALU_OP3
    lda #$FF
    sta VT_ALU_MUL_LO
    sta VT_ALU_MUL_HI
    jsr alu_wait
    sta alu_stat+1
    ldx #0
@r2:
    lda VT_ALU_OP0,x
    sta alu_m2,x
    inx
    cpx #4
    bne @r2

    ; --- Case 3: $00123456 / $0123 -> Q=$00001003, R=$00ED ---
    lda #$56
    sta VT_ALU_OP0
    lda #$34
    sta VT_ALU_OP1
    lda #$12
    sta VT_ALU_OP2
    lda #$00
    sta VT_ALU_OP3
    lda #$23
    sta VT_ALU_DIV_LO
    lda #$01
    sta VT_ALU_DIV_HI           ; triggers 32/16 div
    jsr alu_wait
    sta alu_stat+2
    ldx #0
@r3:
    lda VT_ALU_OP0,x
    sta alu_dq,x
    inx
    cpx #4
    bne @r3
    lda VT_ALU_MUL_LO
    sta alu_dr+0
    lda VT_ALU_MUL_HI
    sta alu_dr+1

    jsr probe_alu_div0
    ldx #0
    jsr probe_alu_busy
    lda #VT_CPU_FULL
    sta VT_CPU_CTRL
    ldx #2
    jsr probe_alu_busy
    lda #VT_CPU_NES
    sta VT_CPU_CTRL

    ; Compare results against expected values
    ldx #0
@c1:
    lda alu_m1,x
    cmp exp_m1,x
    bne @chk2
    inx
    cpx #4
    bne @c1
    lda alu_ok_bits
    ora #$01
    sta alu_ok_bits

@chk2:
    ldx #0
@c2:
    lda alu_m2,x
    cmp exp_m2,x
    bne @chk3
    inx
    cpx #4
    bne @c2
    lda alu_ok_bits
    ora #$02
    sta alu_ok_bits

@chk3:
    ldx #0
@c3:
    lda alu_dq,x
    cmp exp_dq,x
    bne @done
    inx
    cpx #4
    bne @c3
    lda alu_dr+0
    cmp exp_dr+0
    bne @done
    lda alu_dr+1
    cmp exp_dr+1
    bne @done
    lda alu_ok_bits
    ora #$04
    sta alu_ok_bits

@done:
    lda alu_ok_bits
    cmp #$07
    beq @ok
    lda #STAT_ERR
    sta test_status+2
    rts
@ok:
    lda #STAT_OK
    sta test_status+2
    rts
.endproc

; Divide by zero, then read the result registers and their mirror.
.proc probe_alu_div0
    jsr load_dividend
    lda #0
    sta VT_ALU_DIV_LO
    sta VT_ALU_DIV_HI
    jsr alu_wait
    ldx #5
@read:
    lda VT_ALU_OP0,x
    sta alu_div0,x
    lda VT_ALU_RESULT,x
    sta alu_mirror,x
    dex
    bpl @read
    rts
.endproc

; Read $4136 in the instruction after each trigger. Stores to alu_busy + X.
.proc probe_alu_busy
    lda #$FF
    sta VT_ALU_OP0
    sta VT_ALU_OP1
    sta VT_ALU_MUL_LO
    sta VT_ALU_MUL_HI
    lda VT_ALU_DIV_LO
    sta alu_busy+0,x
    jsr alu_wait
    jsr load_dividend
    lda #$23
    sta VT_ALU_DIV_LO
    lda #$01
    sta VT_ALU_DIV_HI
    lda VT_ALU_DIV_LO
    sta alu_busy+1,x
    jmp alu_wait
.endproc

; Load the dividend $00123456.
.proc load_dividend
    lda #$56
    sta VT_ALU_OP0
    lda #$34
    sta VT_ALU_OP1
    lda #$12
    sta VT_ALU_OP2
    lda #$00
    sta VT_ALU_OP3
    rts
.endproc

.proc run_test_alu
@rerun:
    jsr ppu_off
    jsr probe_alu
    jsr draw_alu_page
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.proc draw_alu_page
    jsr clear_screen
    PRINT_STR 2, 2, str_alu_title
    PRINT_STR 3, 2, str_alu_rule

    ; Mul 1
    PRINT_STR 5, 2, str_m1_eq
    PRINT_STR 6, 3, str_got
    SET_PTR alu_m1
    jsr print_u32
    lda #' '
    jsr putc
    lda alu_ok_bits
    and #$01
    jsr print_pass_fail

    ; Mul 2
    PRINT_STR 9, 2, str_m2_eq
    PRINT_STR 10, 3, str_got
    SET_PTR alu_m2
    jsr print_u32
    lda #' '
    jsr putc
    lda alu_ok_bits
    and #$02
    jsr print_pass_fail

    ; Div 1
    PRINT_STR 13, 2, str_d1_eq
    PRINT_STR 14, 3, str_gotq
    SET_PTR alu_dq
    jsr print_u32
    PRINT_STR 15, 3, str_gotr
    lda alu_dr+1
    ldx alu_dr+0
    jsr print_hex16
    lda #' '
    jsr putc
    lda alu_ok_bits
    and #$04
    jsr print_pass_fail

    ; $4136 status bytes: first read after each trigger, and last poll
    PRINT_HEX4_AT 17, 2, str_busy, alu_busy
    PRINT_STR 18, 2, str_st
    lda alu_stat+0
    jsr print_hex
    lda alu_stat+1
    jsr print_hex
    lda alu_stat+2
    jsr print_hex

    PRINT_HEX4_AT 20, 2, str_div0, alu_div0
    lda alu_div0+4
    jsr print_hex
    lda alu_div0+5
    jsr print_hex
    PRINT_HEX4_AT 21, 2, str_mirror, alu_mirror
    lda alu_mirror+4
    jsr print_hex
    lda alu_mirror+5
    jsr print_hex

    PRINT_STR 23, 2, str_alu_rule
    PRINT_STR 24, 2, str_alu_keys
    jmp ppu_on
.endproc

.segment "TEST_RODATA"
exp_m1:        .dword $06260060
exp_m2:        .dword $FFFE0001
exp_dq:        .dword $00001003
exp_dr:        .word  $00ED

str_alu_title: .asciiz "TEST 3: HW ALU $4130-$4137"
str_alu_rule:  .asciiz "----------------------------"
str_m1_eq:     .asciiz "1234*5678 EXP 06260060"
str_m2_eq:     .asciiz "FFFF*FFFF EXP FFFE0001"
str_d1_eq:     .asciiz "123456/123 Q:1003 R:00ED"
str_got:       .asciiz "GOT: "
str_gotq:      .asciiz "Q  : "
str_gotr:      .asciiz "R  : "
str_busy:      .asciiz "$4136 AT ONCE: "
str_st:        .asciiz "$4136 AT END : "
str_div0:      .asciiz "123456/0  : "
str_mirror:    .asciiz "$4138-413D: "
str_alu_keys:  .asciiz "A:RE-RUN   B:MENU"
