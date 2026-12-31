; Guided steps for tests 5-7, whose results only a person can see or hear.
; Each step shows a card that says what to expect, then the picture or tone, then
; asks whether it matched. A results page follows the last step.

.include "tester.inc"

STEP_MAX   = 6
CARD_NL    = $0A                ; next line in card text; the first line is the title

.segment "BSS"
step_first:     .res 1          ; card of the first step
step_count:     .res 1
step_index:     .res 1          ; current step, 0-based
step_sound:     .res 1          ; nonzero: play while the card stays visible
step_show:      .res 2          ; address - 1 of the routine that starts a step
step_results:   .res STEP_MAX   ; 0 = no answer, STEP_YES, STEP_NO

.segment "CODE"                 ; PRG_HI: PRG_LO is nearly full

; Run the steps that step_first, step_count, step_sound and step_show describe
; (RUN_STEPS macro). Returns A = STAT_OK if all matched, STAT_ERR if any did not,
; or STAT_NONE if the user left early.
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
    ldx step_count
@check:
    lda step_results-1,x
    cmp #STEP_YES
    bne @failed
    dex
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
    lda step_first
    clc
    adc step_index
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
    lda step_first
    clc
    adc step_index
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

; Point ptr_lo/ptr_hi at card A.
.proc set_card_ptr
    tax
    lda card_lo,x
    sta ptr_lo
    lda card_hi,x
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

.define CARDS card_g0, card_g1, card_g2, card_g3, card_s0, card_s1, card_s2, card_s3, card_s4, card_s5, card_a0, card_a1, card_a2, card_a3
card_lo: .lobytes CARDS
card_hi: .hibytes CARDS

; Card text: at most 28 characters a line and 16 lines; titles at most 24.
card_g0:
    .byte "5.1 RGB555 COLORS", CARD_NL, CARD_NL
    .byte "3 SQUARES, LEFT TO RIGHT:", CARD_NL
    .byte " BLUE, GREEN, RED", CARD_NL, CARD_NL
    .byte "THE TEXT MAY CHANGE COLOR.", 0
card_g1:
    .byte "5.2 4BPP SPRITES IN RAM", CARD_NL, CARD_NL
    .byte "BLACK SCREEN WITH 15 THIN", CARD_NL
    .byte "SEPARATE BARS IN THE MIDDLE.", CARD_NL
    .byte "LEFT TO RIGHT:", CARD_NL
    .byte " BLUE, GREEN, RED,", CARD_NL
    .byte " CYAN, YELLOW, MAGENTA,", CARD_NL
    .byte " WHITE, 8 GREYS THAT GET", CARD_NL
    .byte " LIGHTER", 0
card_g2:
    .byte "5.3 4BPP BACKGROUND", CARD_NL, CARD_NL
    .byte "16 WIDE STRIPES THAT TOUCH.", CARD_NL
    .byte "LEFT TO RIGHT:", CARD_NL
    .byte " BLACK, BLUE, GREEN, RED,", CARD_NL
    .byte " CYAN, YELLOW, MAGENTA,", CARD_NL
    .byte " WHITE, 8 GREYS THAT GET", CARD_NL
    .byte " LIGHTER", CARD_NL, CARD_NL
    .byte "BELOW THEM: A BAND OF VERY", CARD_NL
    .byte "FINE COLORED STRIPES", 0
card_g3:
    .byte "5.4 8BPP BACKGROUND", CARD_NL, CARD_NL
    .byte "A TABLE OF 256 COLORS:", CARD_NL
    .byte " BLACK AT TOP LEFT,", CARD_NL
    .byte " MORE RED TO THE BOTTOM,", CARD_NL
    .byte " MORE GREEN TO THE RIGHT", CARD_NL, CARD_NL
    .byte "ABOVE AND BELOW: BLACK AND", CARD_NL
    .byte "DARK BLUE LINES", 0
card_s0:
    .byte "6.1 STANDARD SPRITES", CARD_NL, CARD_NL
    .byte "2 ROWS OF 8 SMALL SQUARES", CARD_NL
    .byte "WITH A BORDER.", CARD_NL
    .byte "INSIDE, LEFT TO RIGHT:", CARD_NL
    .byte " BLACK, RED, BLUE, MAGENTA,", CARD_NL
    .byte " THEN THE SAME AGAIN", 0
card_s1:
    .byte "6.2 16X16 4BPP, $4014", CARD_NL, CARD_NL
    .byte "DARK BLUE SCREEN.", CARD_NL
    .byte "5 ROWS OF 16 COLORED BOXES", CARD_NL
    .byte "THAT TOUCH EACH OTHER.", CARD_NL, CARD_NL
    .byte "4 ROWS: ONLY 64 SPRITES WORK", 0
card_s2:
    .byte "6.3 8X16 8BPP, $4014", CARD_NL, CARD_NL
    .byte "PURPLE SCREEN.", CARD_NL
    .byte "5 ROWS OF 16 NARROW BOXES", CARD_NL
    .byte "WITH GAPS BETWEEN THEM.", CARD_NL, CARD_NL
    .byte "4 ROWS: ONLY 64 SPRITES WORK", 0
card_s3:
    .byte "6.4 16X16 4BPP, $4201", CARD_NL, CARD_NL
    .byte "DARK GREEN SCREEN.", CARD_NL
    .byte "THE SAME BOXES AS IN 6.2.", CARD_NL, CARD_NL
    .byte "NO BOXES: $4201 COPY FAILS", 0
card_s4:
    .byte "6.5 8X16 8BPP, $4201", CARD_NL, CARD_NL
    .byte "TEAL SCREEN.", CARD_NL
    .byte "THE SAME BOXES AS IN 6.3.", CARD_NL, CARD_NL
    .byte "NO BOXES: $4201 COPY FAILS", 0
card_s5:
    .byte "6.6 VT03 WIDE SPRITES", CARD_NL, CARD_NL
    .byte "1 ROW OF 7 BORDERED SHAPES,", CARD_NL
    .byte "TWICE AS WIDE AS IN 6.1.", CARD_NL, CARD_NL
    .byte "SMALL SQUARES: NO WIDE MODE", 0
card_a0:
    .byte "7.1 APU1 TONE", CARD_NL, CARD_NL
    .byte "DO YOU HEAR A STEADY, LOW", CARD_NL
    .byte "TONE NOW?", 0
card_a1:
    .byte "7.2 APU1 WITH $201E=$10", CARD_NL, CARD_NL
    .byte "THE SAME LOW TONE?", CARD_NL, CARD_NL
    .byte "SILENCE: THE STOCK LAUNCHER", CARD_NL
    .byte "SETTING MUTES THE APU", 0
card_a2:
    .byte "7.3 APU2 SQUARE 1, $4020", CARD_NL, CARD_NL
    .byte "A HIGHER TONE THAN IN 7.1?", CARD_NL, CARD_NL
    .byte "SILENCE: NO SECOND APU", 0
card_a3:
    .byte "7.4 APU2 SQUARE 2, $4024", CARD_NL, CARD_NL
    .byte "THE HIGHEST TONE?", CARD_NL, CARD_NL
    .byte "SILENCE: NO SECOND APU", 0
