; Result pages for automatic tests. A table of CHECK, SHOW and NOTE rows
; (tester.inc) names the result bytes, the expected bytes and a label.

.include "tester.inc"

ROW_FIRST  = 5                  ; screen row of the first table row
COL_LABEL  = 2
COL_BYTES  = 18
COL_RESULT = 27

.segment "ZEROPAGE"
chk_row:        .res 2          ; current table row

.segment "BSS"
chk_title:      .res 2
chk_table:      .res 2
chk_line:       .res 1          ; screen row of the current table row

.segment "CODE"

; Compare every CHECK row of chk_table. Returns A = STAT_OK or STAT_ERR.
.proc checks_status
    jsr first_row
@row:
    jsr row_matches
    beq @failed
    jsr next_row
    bne @row
    lda #STAT_OK
    rts
@failed:
    lda #STAT_ERR
    rts
.endproc

; Draw chk_title and every row of chk_table.
.proc draw_checks
    jsr clear_screen
    ldy #2
    ldx #COL_LABEL
    jsr set_cursor
    lda chk_title
    sta ptr_lo
    lda chk_title+1
    sta ptr_hi
    jsr puts
    PRINT_STR 3, COL_LABEL, str_chk_rule
    lda #ROW_FIRST
    sta chk_line
    jsr first_row
@row:
    ldy chk_line
    ldx #COL_LABEL
    jsr set_cursor
    jsr label_offset
    clc
    adc chk_row
    sta ptr_lo
    lda chk_row+1
    adc #0
    sta ptr_hi
    jsr puts
    ldy #0
    lda (chk_row),y
    beq @next                   ; NOTE

    ldy chk_line
    ldx #COL_BYTES
    jsr set_cursor
    jsr row_bytes
    ldy #0
@byte:
    sty tmp3
    lda (ptr_lo),y
    jsr print_hex
    ldy tmp3
    iny
    tya
    ldy #0
    cmp (chk_row),y
    tay
    bcc @byte

    ldy #1
    lda (chk_row),y
    beq @next                   ; SHOW
    ldy chk_line
    ldx #COL_RESULT
    jsr set_cursor
    jsr row_matches
    beq @bad
    PUTS_ADDR str_chk_ok
    jmp @next
@bad:
    PUTS_ADDR str_chk_bad
@next:
    inc chk_line
    jsr next_row
    bne @row
    PRINT_STR 23, COL_LABEL, str_chk_rule
    PRINT_STR 24, COL_LABEL, str_chk_keys
    jmp ppu_on
.endproc

.proc first_row
    lda chk_table
    sta chk_row
    lda chk_table+1
    sta chk_row+1
    rts
.endproc

; Go to the next row. Z is set at the end of the table.
.proc next_row
    jsr label_offset
    tay
@char:
    lda (chk_row),y
    beq @end
    iny
    bne @char
@end:
    iny
    tya
    clc
    adc chk_row
    sta chk_row
    bcc @same_page
    inc chk_row+1
@same_page:
    ldy #0
    lda (chk_row),y
    cmp #CHECKS_END
    rts
.endproc

; Return A = offset of the label in the current row.
.proc label_offset
    ldy #1
    lda (chk_row),y
    beq @none                   ; SHOW and NOTE have no expected bytes
    dey
    lda (chk_row),y
@none:
    clc
    adc #4
    rts
.endproc

; Point ptr_lo/ptr_hi at the result bytes of the current row.
.proc row_bytes
    ldy #2
    lda (chk_row),y
    sta ptr_lo
    iny
    lda (chk_row),y
    sta ptr_hi
    rts
.endproc

; Return A = 0 and Z set if the current row is a CHECK row that does not match.
.proc row_matches
    jsr row_bytes
    ldy #1
    lda (chk_row),y
    beq @ok
    dey
    lda (chk_row),y
    tay
    dey
@byte:
    lda (ptr_lo),y
    sta tmp0
    sty tmp1
    tya
    clc
    adc #4
    tay
    lda (chk_row),y
    cmp tmp0
    bne @bad
    ldy tmp1
    dey
    bpl @byte
@ok:
    lda #1
    rts
@bad:
    lda #0
    rts
.endproc

.segment "RODATA"
str_chk_rule:  .asciiz "----------------------------"
str_chk_ok:    .asciiz "OK"
str_chk_bad:   .asciiz "ER"
str_chk_keys:  .asciiz "A:RE-RUN   B:MENU"
