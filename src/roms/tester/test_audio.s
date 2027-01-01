; Test 7: Primary 2A03 APU1 ($4000-$4015) vs VT03 2nd APU ($4020-$4035).
; Guided steps (steps.s): the user answers whether each tone is audible. APU1 also
; plays with $201E = $10, which the stock launcher sets and R14 treats as mute.

.include "tester.inc"

.segment "TEST_CODE"

.proc run_test_audio
    RUN_STEPS CARD_AUDIO, 4, play_step, 1
    cmp #STAT_NONE              ; the user left early
    beq @set
    lda step_results            ; only APU1 must work; APU2 may not exist
    cmp #STEP_YES
    beq @ok
    lda #STAT_ERR
    bne @set
@ok:
    lda #STAT_OK
@set:
    sta test_status+0
    rts
.endproc

; Start the tone of step A. restore_safe_state has silenced both APUs.
.proc play_step
    cmp #1
    bcc play_apu1_tone
    bne @apu2
    lda #VT_VID2_BIT4
    sta VT_EXT_VID2
    jmp play_apu1_tone
@apu2:
    pha
    lda #VT_APU2_DAC_EN
    sta VT_APU2_DAC
    pla
    cmp #3
    bcc play_apu2_sq1
    jmp play_apu2_sq2
.endproc

.proc play_apu1_tone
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
    rts
.endproc

.proc play_apu2_sq1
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
    rts
.endproc

.proc play_apu2_sq2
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
    rts
.endproc
