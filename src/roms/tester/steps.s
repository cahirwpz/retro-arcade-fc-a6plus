; Guided steps for tests 5-7, whose results only a person can see or hear.
; Each step shows a card that says what to expect, then the picture or tone, then
; asks whether it matched. A results page follows the last step.

.include "tester.inc"

STEP_MAX   = 8

.segment "BSS"
step_cards:     .res 2          ; table of card addresses
step_count:     .res 1
step_index:     .res 1          ; current step, 0-based
step_sound:     .res 1          ; nonzero: play while the card stays visible
step_show:      .res 2          ; address - 1 of the routine that starts a step
step_known:     .res 1          ; bit n set: the known answer to step n is STEP_NO
step_results:   .res STEP_MAX   ; 0 = no answer, STEP_YES, STEP_NO

.segment "CODE"

; Run the steps that the RUN_STEPS macro describes. Returns A = STAT_OK if all answers
; are as known, STAT_ERR if any is not, or STAT_NONE if the user left early.
.proc run_steps
    ldx #(STEP_MAX - 1)
    lda #0
    sta step_index
@clear:
    sta step_results,x
    dex
    bpl @clear

@step:
    jsr restore_safe_state      ; also blanks the screen and stops the APU
    jsr draw_card
    lda step_sound
    bne @show
@confirm:
    jsr wait_answer
    cmp #STEP_NO
    beq @confirm                ; SELECT has no meaning before the picture
    cmp #0
    beq @left
@show:
    jsr start_step
    jsr wait_answer
    cmp #0
    beq @left
    ldx step_index
    sta step_results,x
    inx
    stx step_index
    cpx step_count
    bcc @step

    jsr restore_safe_state
    jsr draw_results
    jsr wait_answer
    ldx #0
@check:
    lsr step_known
    lda #STEP_YES
    adc #0                      ; STEP_NO if the bit was set
    cmp step_results,x
    bne @failed
    inx
    cpx step_count
    bne @check
    lda #STAT_OK
    rts
@failed:
    lda #STAT_ERR
    rts
@left:
    lda #STAT_NONE
    rts
.endproc

.proc start_step
    lda step_show+1
    pha
    lda step_show
    pha
    lda step_index
    rts
.endproc

; Wait for a button: A returns STEP_YES, SELECT returns STEP_NO, B returns 0.
.proc wait_answer
@loop:
    jsr wait_vblank
    jsr read_pad
    lda pad_new
    and #BUTTON_B
    bne @exit
    lda pad_new
    and #BUTTON_A
    bne @yes
    lda pad_new
    and #BUTTON_SELECT
    beq @loop
    lda #STEP_NO
    rts
@yes:
    lda #STEP_YES
    rts
@exit:
    lda #0
    rts
.endproc

.proc draw_card
    jsr clear_screen
    jsr set_card_ptr
    lda #3
    jsr print_card
    lda step_sound
    bne @sound
    PRINT_STR 20, 2, str_step_show
    PRINT_STR 21, 2, str_step_then
    jmp @keys
@sound:
    PRINT_STR 21, 2, str_step_heard
@keys:
    PRINT_STR 22, 2, str_step_differs
    PRINT_STR 24, 2, str_step_menu
    jmp ppu_on
.endproc

; List every step title with its answer.
.proc draw_results
    jsr clear_screen
    PRINT_STR 3, 2, str_step_results
    lda #0
    sta step_index
@row:
    lda step_index
    asl a
    adc #6                      ; carry is clear: step_index < 128
    tay
    ldx #2
    jsr set_cursor
    ldx step_index
    lda step_results,x
    cmp #STEP_YES
    beq @yes
    PUTS_ADDR str_step_no
    jmp @title
@yes:
    PUTS_ADDR str_step_yes
@title:
    jsr set_card_ptr
    ldy #0
@char:
    lda (ptr_lo),y
    cmp #CARD_NL
    beq @next
    jsr putc                    ; keeps Y
    iny
    bne @char
@next:
    inc step_index
    lda step_index
    cmp step_count
    bcc @row
    PRINT_STR 24, 2, str_step_menu
    jmp ppu_on
.endproc

; Point ptr_lo/ptr_hi at the card of the current step.
.proc set_card_ptr
    lda step_cards
    sta ptr_lo
    lda step_cards+1
    sta ptr_hi
    lda step_index
    asl a
    tay
    lda (ptr_lo),y
    tax
    iny
    lda (ptr_lo),y
    stx ptr_lo
    sta ptr_hi
    rts
.endproc

; Print the card at ptr_lo/ptr_hi from row A, column 2. Any length.
.proc print_card
    sta row_cur
@line:
    ldy row_cur
    ldx #2
    jsr set_cursor
@char:
    ldy #0
    lda (ptr_lo),y
    beq @done
    inc ptr_lo
    bne @print
    inc ptr_hi
@print:
    cmp #CARD_NL
    beq @newline
    jsr putc
    jmp @char
@newline:
    inc row_cur
    jmp @line
@done:
    rts
.endproc

.segment "RODATA"
str_step_show:    .asciiz "A     : SHOW THE PICTURE"
str_step_then:    .asciiz "THEN A: IT MATCHES"
str_step_heard:   .asciiz "A     : I HEAR IT"
str_step_differs: .asciiz "SELECT: IT DOES NOT"
str_step_menu:    .asciiz "B     : MENU"
str_step_results: .asciiz "RESULTS"
str_step_yes:     .asciiz "YES "
str_step_no:      .asciiz "NO  "
