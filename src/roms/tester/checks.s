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
    bne @failed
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
    lda chk_row
    clc
    adc #ROW_LABEL
    sta ptr_lo
    lda chk_row+1
    adc #0
    sta ptr_hi
    jsr puts

    ldy chk_line
    ldx #COL_BYTES
    jsr set_cursor
    jsr point_at_result
@byte:
    cpy tmp0
    beq @verdict
    lda (ptr_lo),y
    jsr print_hex               ; keeps Y
    iny
    bne @byte

@verdict:
    ldy #ROW_COMPARE
    lda (chk_row),y
    beq @next
    ldy chk_line
    ldx #COL_RESULT
    jsr set_cursor
    jsr row_matches
    bne @bad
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
    ldy #(ROW_LABEL - 1)
@char:
    iny
    lda (chk_row),y
    bne @char
    tya
    sec                         ; skip the 0 byte as well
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

; Set ptr_lo/ptr_hi = ROW_RESULT, tmp0 = ROW_END and Y = ROW_EXPECTED.
.proc point_at_result
    ldy #ROW_END
    lda (chk_row),y
    sta tmp0
    ldy #ROW_RESULT
    lda (chk_row),y
    sta ptr_lo
    iny
    lda (chk_row),y
    sta ptr_hi
    iny
    rts
.endproc

; Set Z unless the current row is a CHECK row that differs from its expected bytes.
.proc row_matches
    ldy #ROW_COMPARE
    lda (chk_row),y
    beq @done
    jsr point_at_result
@byte:
    lda (ptr_lo),y
    cmp (chk_row),y
    bne @done
    iny
    cpy tmp0
    bne @byte
@done:
    rts
.endproc

.segment "RODATA"
str_chk_rule:  .asciiz "----------------------------"
str_chk_ok:    .asciiz "OK"
str_chk_bad:   .asciiz "ER"
str_chk_keys:  .asciiz "A:RE-RUN   B:MENU"
