; Test 7: Primary 2A03 APU1 ($4000-$4015) vs VT03 2nd APU ($4020-$4035).
; Controls: A=APU1 440Hz, RIGHT=APU2 Sq1 660Hz, LEFT=APU2 Sq2 880Hz,
; SELECT=silence all, B=return to menu.

.include "tester.inc"

.segment "TEST_CODE"

.proc run_test_audio
    lda #0
    sta sub_mode                ; 0=silent, 1=APU1, 2=APU2 Sq1, 3=APU2 Sq2
    jsr silence_all_apu
    jsr draw_audio_page

@loop:
    jsr wait_vblank
    jsr update_audio_status
    jsr read_pad

    lda pad_new
    and #BUTTON_B
    bne @exit

    lda pad_new
    and #BUTTON_A
    beq @chk_right
    jsr play_apu1_tone
    jmp @loop

@chk_right:
    lda pad_new
    and #BUTTON_RIGHT
    beq @chk_left
    jsr play_apu2_sq1
    jmp @loop

@chk_left:
    lda pad_new
    and #BUTTON_LEFT
    beq @chk_sel
    jsr play_apu2_sq2
    jmp @loop

@chk_sel:
    lda pad_new
    and #BUTTON_SELECT
    beq @loop
    jsr silence_all_apu
    jmp @loop

@exit:
    jmp silence_all_apu
.endproc

.proc silence_all_apu
    lda #0
    sta APU_STATUS
    sta VT_APU2_STATUS
    sta VT_APU2_SQ2_VOL         ; also VT_DMA_SRC_LO
    sta VT_DMA_CTRL
    sta sub_mode
    rts
.endproc

.proc play_apu1_tone
    jsr silence_all_apu
    lda #APU_EN_SQ1
    sta APU_STATUS
    lda #(SQ_DUTY_50 | VOL_HALT | VOL_CONSTANT | $0C)
    sta APU_SQ1_VOL
    lda #0
    sta APU_SQ1_SWEEP
    lda #$FD                    ; ~440 Hz on 1.79 MHz 2A03
    sta APU_SQ1_LO
    lda #$08                    ; length index 1, timer hi 0
    sta APU_SQ1_HI
    lda #1
    sta sub_mode
    rts
.endproc

.proc play_apu2_sq1
    jsr silence_all_apu
    lda #APU_EN_SQ1
    sta VT_APU2_STATUS
    lda #(SQ_DUTY_50 | VOL_HALT | VOL_CONSTANT | $0C)
    sta VT_APU2_SQ1_VOL
    lda #0
    sta VT_APU2_SQ1_SWP
    lda #$A8                    ; ~660 Hz
    sta VT_APU2_SQ1_LO
    lda #$08
    sta VT_APU2_SQ1_HI
    lda #2
    sta sub_mode
    rts
.endproc

.proc play_apu2_sq2
    jsr silence_all_apu
    lda #APU_EN_SQ2
    sta VT_APU2_STATUS
    lda #(SQ_DUTY_50 | VOL_HALT | VOL_CONSTANT | $0C)
    sta VT_APU2_SQ2_VOL
    lda #0
    sta VT_APU2_SQ2_SWP
    lda #$7E                    ; ~880 Hz
    sta VT_APU2_SQ2_LO
    lda #$08
    sta VT_APU2_SQ2_HI
    lda #3
    sta sub_mode
    rts
.endproc

.proc draw_audio_page
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_aud_title
    PRINT_STR 3, 2, str_aud_rule

    PRINT_STR 6, 2, str_aud_act
    PRINT_STR 8, 2, str_aud_s15
    PRINT_STR 9, 2, str_aud_s35

    PRINT_STR 12, 2, str_aud_k1
    PRINT_STR 14, 2, str_aud_k2
    PRINT_STR 16, 2, str_aud_k3
    PRINT_STR 18, 2, str_aud_k4
    PRINT_STR 20, 2, str_aud_note

    PRINT_STR 23, 2, str_aud_rule
    PRINT_STR 24, 2, str_aud_keys
    jsr update_audio_status_raw
    jmp ppu_on
.endproc

.proc update_audio_status
    jsr update_audio_status_raw
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    rts
.endproc

.proc update_audio_status_raw
    ldy #6
    ldx #12
    jsr set_cursor
    ldx sub_mode
    lda aud_lbl_lo,x
    sta ptr_lo
    lda aud_lbl_hi,x
    sta ptr_hi
    jsr puts

    ldy #8
    ldx #20
    jsr set_cursor
    lda APU_STATUS
    jsr print_hex

    ldy #9
    ldx #20
    jsr set_cursor
    lda VT_APU2_STATUS
    jmp print_hex
.endproc

.segment "TEST_RODATA"
aud_lbl_lo:
    .byte <str_am_off, <str_am_1, <str_am_2a, <str_am_2b
aud_lbl_hi:
    .byte >str_am_off, >str_am_1, >str_am_2a, >str_am_2b

str_aud_title: .asciiz "TEST 7: AUDIO APU1 VS APU2"
str_aud_rule:  .asciiz "----------------------------"
str_aud_act:   .asciiz "ACTIVE  : "
str_aud_s15:   .asciiz "APU1 STAT $4015: $"
str_aud_s35:   .asciiz "APU2 STAT $4035: $"
str_aud_k1:    .asciiz "A     : APU1 SQ1 440HZ"
str_aud_k2:    .asciiz "RIGHT : APU2 SQ1 $4020"
str_aud_k3:    .asciiz "LEFT  : APU2 SQ2 $4024"
str_aud_k4:    .asciiz "SELECT: SILENCE ALL"
str_aud_note:  .asciiz "(APU2 SILENT => REMOVED)"
str_aud_keys:  .asciiz "B:MENU"
str_am_off:    .asciiz "SILENT      "
str_am_1:      .asciiz "APU1 440HZ  "
str_am_2a:     .asciiz "APU2 SQ1 $20"
str_am_2b:     .asciiz "APU2 SQ2 $24"
