; Test 10: button check. Press the printed buttons in the listed order; each row
; shows the raw bits and the name that read_pad gives them. No button has to work
; as expected: holding any button for two seconds returns to the menu.

.include "tester.inc"

PAD_ROWS     = 12
PAD_ROW0     = 8                ; screen row of the first entry
PAD_SETTLE   = 60               ; unchanged frames before the idle state is taken
PAD_RELEASE  = 8                ; idle frames that end a press (hides turbo gaps)
PAD_HOLD     = 120              ; frames that leave the test
.assert <PAD_HOLD = PAD_HOLD, error, "PAD_HOLD must fit in a byte"

.segment "BSS"
; Each sample is $4016 bit 0, $4016 bit 1, $4017 bit 0, $4017 bit 1 (8 reads each).
raw_now:        .res 4
raw_idle:       .res 4          ; bits that read as set with no button pressed
raw_last:       .res 4
raw_count:      .res 1          ; frame counter: settle, hold or release
raw_row:        .res 1          ; next entry, 0-based

.segment "CODE"                 ; PRG_HI: PRG_LO is nearly full

.proc run_test_pad
    jsr draw_pad_page

    ; Take the idle state once nothing has changed for a second.
    lda #0
    sta raw_row
    sta raw_count
@settle:
    jsr wait_vblank
    jsr sample_raw
    ldx #3
@same:
    lda raw_now,x
    cmp raw_last,x
    beq @next
    sta raw_last,x
    lda #0
    sta raw_count
@next:
    dex
    bpl @same
    inc raw_count
    lda raw_count
    cmp #PAD_SETTLE
    bcc @settle
    ldx #3
@idle:
    lda raw_now,x
    sta raw_idle,x
    dex
    bpl @idle
    jsr wait_vblank
    jsr draw_marker

@wait_press:
    jsr wait_vblank
    jsr sample_raw
    jsr raw_pressed
    beq @wait_press
    jsr wait_vblank             ; let the contacts settle, then sample again
    jsr wait_vblank
    jsr sample_raw
    jsr raw_pressed
    beq @wait_press
    lda raw_row
    cmp #PAD_ROWS
    bcs @hold                   ; list full: only wait for the exit
    jsr wait_vblank
    jsr draw_press
    inc raw_row
    jsr wait_vblank
    jsr draw_marker
@hold:
    lda #0
    sta raw_count
@held:
    jsr wait_vblank
    inc raw_count
    lda raw_count
    cmp #PAD_HOLD
    bcs @exit
    jsr sample_raw
    jsr raw_pressed
    bne @held

    lda #0
    sta raw_count
@release:
    jsr wait_vblank
    jsr sample_raw
    jsr raw_pressed
    bne @bounce
    inc raw_count
    lda raw_count
    cmp #PAD_RELEASE
    bcc @release
    jmp @wait_press
@bounce:
    lda #0
    sta raw_count
    beq @release
@exit:
    rts
.endproc

; Read both data lines of both controller ports into raw_now.
.proc sample_raw
    lda #JOY_STROBE
    sta JOY1
    lda #0
    sta JOY1
    ldx #8
@bit:
    lda JOY1
    lsr a
    rol raw_now+0
    lsr a
    rol raw_now+1
    lda JOY2_FRAME
    lsr a
    rol raw_now+2
    lsr a
    rol raw_now+3
    dex
    bne @bit
    rts
.endproc

; Set raw_now to the bits that differ from idle. Z is clear if there are any.
.proc raw_pressed
    ldx #3
@loop:
    lda raw_now,x
    eor raw_idle,x
    sta raw_now,x
    dex
    bpl @loop
    lda raw_now+0
    ora raw_now+1
    ora raw_now+2
    ora raw_now+3
    rts
.endproc

.proc draw_pad_page
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_pad_title
    PRINT_STR 3, 2, str_pad_help1
    PRINT_STR 4, 2, str_pad_help2
    PRINT_STR 6, 3, str_pad_head
    lda #0
    sta tmp0
@row:
    lda tmp0
    clc
    adc #PAD_ROW0
    tay
    ldx #3
    jsr set_cursor
    ldx tmp0
    cpx #8
    bcc @named
    ldx #8                      ; "OTHER"
@named:
    lda pad_order,x
    jsr print_pad_name
    inc tmp0
    lda tmp0
    cmp #PAD_ROWS
    bcc @row
    PRINT_STR 22, 2, str_pad_exit1
    PRINT_STR 23, 2, str_pad_exit2
    jmp ppu_on
.endproc

; Move the ">" to entry raw_row. Call in vblank.
.proc draw_marker
    ldx raw_row
    beq @new
    lda #' '
    jsr put_marker
@new:
    ldx raw_row
    inx
    cpx #(PAD_ROWS + 1)
    bcs @scroll
    lda #'>'
    jsr put_marker
@scroll:
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    rts
.endproc

; Put character A left of entry X (1-based).
.proc put_marker
    pha
    txa
    clc
    adc #(PAD_ROW0 - 1)
    tay
    ldx #1
    jsr set_cursor
    pla
    jmp putc
.endproc

; Show the raw bits and the read_pad name of the press in entry raw_row.
.proc draw_press
    lda raw_row
    clc
    adc #PAD_ROW0
    tay
    ldx #11
    jsr set_cursor
    SET_PTR raw_now
    jsr print_4raw
    lda #' '
    jsr putc
    lda #' '
    jsr putc
    ldx #7                      ; find the only set bit of the byte read_pad uses
    lda raw_now+0
@bit:
    cmp pad_bits,x
    beq @found
    dex
    bpl @bit
    ldx #9                      ; "?"
@found:
    txa
    jsr print_pad_name
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    rts
.endproc

; Print pad_names entry A.
.proc print_pad_name
    tax
    lda pad_name_lo,x
    sta ptr_lo
    lda pad_name_hi,x
    sta ptr_hi
    jmp puts
.endproc

.segment "RODATA"
pad_bits:                       ; index = pad_names entry
    .byte BUTTON_A, BUTTON_B, BUTTON_SELECT, BUTTON_START
    .byte BUTTON_UP, BUTTON_DOWN, BUTTON_LEFT, BUTTON_RIGHT
pad_order:                      ; pad_names entry of each prompt
    .byte 4, 5, 6, 7, 0, 1, 2, 3, 8

.define PAD_NAMES pn_a, pn_b, pn_select, pn_start, pn_up, pn_down, pn_left, pn_right, pn_other, pn_unknown
pad_name_lo: .lobytes PAD_NAMES
pad_name_hi: .hibytes PAD_NAMES
pn_a:          .asciiz "A"
pn_b:          .asciiz "B"
pn_select:     .asciiz "SELECT"
pn_start:      .asciiz "START"
pn_up:         .asciiz "UP"
pn_down:       .asciiz "DOWN"
pn_left:       .asciiz "LEFT"
pn_right:      .asciiz "RIGHT"
pn_other:      .asciiz "OTHER"
pn_unknown:    .asciiz "?"

str_pad_title: .asciiz "TEST 10: BUTTON CHECK"
str_pad_help1: .asciiz "RELEASE ALL. WHEN > APPEARS,"
str_pad_help2: .asciiz "PRESS THE PRINTED BUTTONS:"
str_pad_head:  .asciiz "PRINTED RAW       TESTER"
str_pad_exit1: .asciiz "OTHER: ANY FURTHER BUTTONS"
str_pad_exit2: .asciiz "HOLD ANY FOR 2 SEC: MENU"
