; Screen renderers (summary page and $1000-$10FF hex pages) and UI strings.

.include "dumper.inc"

.macro PRINT_HEX8_ROW row, col, label, buf
    PRINT_STR row, col, label
    SET_PTR buf
    jsr print_8hex
.endmacro

.segment "CODE"

.proc draw_current_page
    jsr ppu_off
    jsr clear_screen
    lda page_id
    beq @summary
    cmp #3
    beq @i2c
    jmp draw_mask_hex_page
@i2c:
    jmp draw_i2c_page
@summary:
    jsr draw_summary_page
    jmp ppu_on
.endproc

.proc draw_summary_page
    PRINT_STR 2, 2, str_title
    PRINT_STR 3, 2, str_rule

    ; Mask ROM summary
    PRINT_STR 5, 2, str_mask_hdr
    lda res_mask_sum+1
    jsr print_hex
    lda res_mask_sum
    jsr print_hex
    PRINT_HEX8_ROW 6, 3, str_m00, res_mask_head
    PRINT_HEX8_ROW 7, 3, str_mf8, res_mask_tail

    ; SPI NOR Flash XIP probes
    PRINT_STR 9, 2, str_flash_hdr
    PRINT_HEX8_ROW 10, 3, str_f3f, res_f3f
    PRINT_HEX8_ROW 11, 3, str_f7f, res_f7f
    PRINT_HEX8_ROW 12, 3, str_f20, res_f20

    ; SD card read probe
    PRINT_STR 14, 2, str_sd_hdr

    PRINT_STR 15, 3, str_sd_init
    lda sd_err_step
    bne @sd_fail
    lda sd_is_sdhc
    bne @sdhc_str
    PUTS_ADDR str_ok_sdsc
    jmp @sd_pre
@sdhc_str:
    PUTS_ADDR str_ok_sdhc
@sd_pre:
    PUTS_ADDR str_pre_pfx
    lda res_pre_mbr
    clc
    adc #'0'
    jsr putc
    jmp @sd_mbr
@sd_fail:
    lda #'E'
    jsr putc
    lda sd_err_step
    jsr print_hex
    PUTS_ADDR str_pre_pfx
    lda res_pre_mbr
    clc
    adc #'0'
    jsr putc
    PUTS_ADDR str_rca_pfx
    lda sd_rca_hi
    jsr print_hex
    lda sd_rca_lo
    jsr print_hex
    PUTS_ADDR str_stat_pfx
    lda res_sd_stat
    jsr print_hex

@sd_mbr:
    ; MBR status
    PRINT_STR 16, 3, str_sd_mbr
    lda res_mbr_ok
    beq @mbr_bad
    PUTS_ADDR str_ok_p1
    SET_PTR res_mbr_p1
    jsr print_u32
    jmp @slots
@mbr_bad:
    PUTS_ADDR str_fail

@slots:
    ; /MASKROM.BIN (rows 17-18) and /FLASH.BIN (rows 19-20) sentinel status
    lda #0
    jsr draw_slot_status
    lda #1
    jsr draw_slot_status

    ; Row 21: 8 MiB flash dump status (if run) or 4 KiB /MASKROM.BIN status
    lda res_fl_done
    bne @show_8m
    jmp @show_mask_wr
@show_8m:
    PRINT_STR 21, 3, str_fl_pfx
    lda res_fl_done
    cmp #1
    bne @fl_err
    PUTS_ADDR str_fl_ok
    lda res_fl_wsum+1
    jsr print_hex
    lda res_fl_wsum+0
    jsr print_hex
    PUTS_ADDR str_fl_r
    lda res_fl_rsum+1
    jsr print_hex
    lda res_fl_rsum+0
    jsr print_hex
    jmp @gpio
@fl_err:
    PUTS_ADDR str_wr_er
    lda res_fl_err
    jsr print_hex
    lda #' '
    jsr putc
    lda res_fl_wsum+1
    jsr print_hex
    lda res_fl_wsum+0
    jsr print_hex
    lda #'/'
    jsr putc
    lda res_fl_rsum+1
    jsr print_hex
    lda res_fl_rsum+0
    jsr print_hex
    jmp @gpio

@show_mask_wr:
    PRINT_STR 21, 3, str_sd_wr
    lda res_wr_ok
    beq @wr_fail
    PUTS_ADDR str_wr_ok
    lda res_wr_sum+1
    jsr print_hex
    lda res_wr_sum+0
    jsr print_hex
    PUTS_ADDR str_wr_c
    lda res_wr_431c
    jsr print_hex
    PUTS_ADDR str_wr_d
    lda res_wr_431d
    jsr print_hex
    jmp @gpio
@wr_fail:
    PUTS_ADDR str_wr_er
    lda res_wr_err
    jsr print_hex
    PUTS_ADDR str_wr_s
    lda res_wr_sum+1
    jsr print_hex
    lda res_wr_sum+0
    jsr print_hex
    PUTS_ADDR str_wr_c
    lda res_wr_431c
    jsr print_hex

@gpio:
    ; GPIO Port B/F pin levels + compact I2C $E0/$E1 status on row 23
    PRINT_STR 22, 2, str_gpio_b
    lda res_gpio_b
    jsr print_hex
    PUTS_ADDR str_gpio_f
    lda res_gpio_f
    jsr print_hex

    PRINT_STR 23, 2, str_i2c_sum
    lda res_i2c_ack
    jsr print_hex
    PUTS_ADDR str_i2c_08
    lda res_i2c_08+0
    jsr print_hex
    lda res_i2c_08+1
    jsr print_hex
    lda res_i2c_08+2
    jsr print_hex
    PUTS_ADDR str_i2c_09
    lda res_i2c_09+0
    jsr print_hex
    lda res_i2c_09+1
    jsr print_hex
    lda res_i2c_09+2
    jsr print_hex

    PRINT_STR 24, 2, str_rule
    PRINT_STR 25, 2, str_keys
    rts
.endproc

; Render 2-row sentinel + LBA + RAW status for slot A (0=MASK, 1=FLASH).
.proc draw_slot_status
    sta tmp1
    tax
    ldy ui_slot_row,x
    ldx #3
    jsr set_cursor
    ldx tmp1
    lda ui_lbl_lo,x
    sta ptr_lo
    lda ui_lbl_hi,x
    sta ptr_hi
    jsr puts

    ldx tmp1
    lda ui_ok_lo,x
    sta ptr_lo
    lda ui_ok_hi,x
    sta ptr_hi
    ldy #0
    lda (ptr_lo),y
    beq @bad
    PUTS_ADDR str_ok_lba
    jmp @lba
@bad:
    PUTS_ADDR str_bad_lba
@lba:
    ldx tmp1
    lda ui_lba_lo,x
    sta ptr_lo
    lda ui_lba_hi,x
    sta ptr_hi
    jsr print_u32

    ldx tmp1
    ldy ui_slot_row,x
    iny
    ldx #9
    jsr set_cursor
    PUTS_ADDR str_raw
    ldx tmp1
    lda ui_raw_lo,x
    sta ptr_lo
    lda ui_raw_hi,x
    sta ptr_hi
    jmp print_4raw
.endproc

; Page 1 ($1000-$107F) or Page 2 ($1080-$10FF) hex view of VT369 mask ROM.
.proc draw_mask_hex_page
    PRINT_STR 2, 2, str_hex_title
    lda page_id
    cmp #1
    beq @p1
    lda #$80
    sta hex_off
    PUTS_ADDR str_hex_hi
    jmp @hdr
@p1:
    lda #$00
    sta hex_off
    PUTS_ADDR str_hex_lo
@hdr:
    PRINT_STR 3, 2, str_rule

    lda #5
    sta row_cur
    lda #16
    sta hex_rows                ; 16 rows * 8 bytes = 128 bytes
@row:
    ldy row_cur
    ldx #2
    jsr set_cursor
    lda #$10
    jsr print_hex
    lda hex_off
    jsr print_hex
    lda #':'
    jsr putc
    lda #' '
    jsr putc
    lda hex_off
    sta ptr_lo
    lda #$10
    sta ptr_hi
    jsr print_8hex
    lda hex_off
    clc
    adc #8
    sta hex_off
    inc row_cur
    dec hex_rows
    bne @row

    PRINT_STR 24, 2, str_rule
    PRINT_STR 25, 2, str_keys
    jmp ppu_on
.endproc

; Page 3: Bit-banged I2C $E0/$E1 regs $08, $09, $C1 (64 B), and $00-$0F.
.proc draw_i2c_page
    PRINT_STR 2, 2, str_i2c_title
    lda res_i2c_ack
    jsr print_hex
    PRINT_STR 3, 2, str_rule

    PRINT_HEX8_ROW 5, 2, str_i2c_r08, res_i2c_08
    PRINT_HEX8_ROW 6, 2, str_i2c_r09, res_i2c_09

    PRINT_STR 8, 2, str_i2c_c1hdr
    lda #9
    sta row_cur
    lda #0
    sta hex_off
    lda #8
    sta hex_rows                ; 8 rows x 8 bytes = 64 bytes (reg $C1)
@c1_row:
    ldy row_cur
    ldx #2
    jsr set_cursor
    lda hex_off
    jsr print_hex
    lda #':'
    jsr putc
    lda #' '
    jsr putc
    lda #<res_i2c_c1
    clc
    adc hex_off
    sta ptr_lo
    lda #>res_i2c_c1
    adc #0
    sta ptr_hi
    jsr print_8hex
    lda hex_off
    clc
    adc #8
    sta hex_off
    inc row_cur
    dec hex_rows
    bne @c1_row

    PRINT_STR 18, 2, str_i2c_lowhdr
    PRINT_HEX8_ROW 19, 2, str_i2c_l00, res_i2c_low
    PRINT_HEX8_ROW 20, 2, str_i2c_l08, res_i2c_low+8

    PRINT_STR 24, 2, str_rule
    PRINT_STR 25, 2, str_keys
    jmp ppu_on
.endproc

; Update backdrop ($3F00) while PPU rendering is OFF during 8 MiB dump/verify
; (A = 0 -> blue $02/$12 for WR, A = 1 -> green $0A/$1A for VF).
; Note: the A6Plus LCD holds solid while PPUMASK = $00 until ppu_on restores it.
.proc draw_flash_progress
    asl a
    sta tmp0
    lda fl_blk
    and #$01
    ora tmp0
    tax
    lda fl_heartbeat_pal,x
    jmp set_backdrop
.endproc

.segment "RODATA"

fl_heartbeat_pal: .byte $02, $12, $0A, $1A

ui_slot_row: .byte 17, 19
ui_lbl_lo:   .byte <str_sd_mask,    <str_sd_flsh
ui_lbl_hi:   .byte >str_sd_mask,    >str_sd_flsh
ui_ok_lo:    .byte <res_mask_ok,    <res_flash_ok
ui_ok_hi:    .byte >res_mask_ok,    >res_flash_ok
ui_lba_lo:   .byte <slot_mask_lba,  <slot_flash_lba
ui_lba_hi:   .byte >slot_mask_lba,  >slot_flash_lba
ui_raw_lo:   .byte <res_mask_raw,   <res_flash_raw
ui_raw_hi:   .byte >res_mask_raw,   >res_flash_raw

str_title:     .asciiz "A6PLUS DUMPER V9 (4K+8M+I2C)"
str_rule:      .asciiz "----------------------------"
str_mask_hdr:  .asciiz "MASK $1000 SUM:"
str_m00:       .asciiz "00:"
str_mf8:       .asciiz "F8:"
str_flash_hdr: .asciiz "FLASH XIP ($4160/$4161)"
str_f3f:       .asciiz "3F:"
str_f7f:       .asciiz "7F:"
str_f20:       .asciiz "20:"
str_sd_hdr:    .asciiz "SD CARD READ PROBE"
str_sd_init:   .asciiz "INIT: "
str_ok_sdhc:   .asciiz "OK SDHC"
str_ok_sdsc:   .asciiz "OK SDSC"
str_pre_pfx:   .asciiz " P"
str_rca_pfx:   .asciiz " R"
str_stat_pfx:  .asciiz " S"
str_sd_mbr:    .asciiz "MBR : "
str_ok_p1:     .asciiz "OK P1="
str_fail:      .asciiz "FAIL/SKIP"
str_sd_mask:   .asciiz "MASK: "
str_sd_flsh:   .asciiz "FLSH: "
str_ok_lba:    .asciiz "OK  LBA="
str_bad_lba:   .asciiz "BAD LBA="
str_raw:       .asciiz "RAW="
str_sd_wr:     .asciiz "WR  : "
str_wr_ok:     .asciiz "OK "
str_wr_er:     .asciiz "ER="
str_wr_s:      .asciiz " S="
str_wr_c:      .asciiz " C="
str_wr_d:      .asciiz " D="
str_fl_pfx:    .asciiz "8M  : "
str_fl_ok:     .asciiz "OK W="
str_fl_r:      .asciiz " R="
str_gpio_b:    .asciiz "GPIO B=$"
str_gpio_f:    .asciiz " F=$"
str_i2c_sum:   .asciiz "I2C A="
str_i2c_08:    .asciiz " 08="
str_i2c_09:    .asciiz " 09="
str_i2c_title: .asciiz "I2C $E0/$E1  ACK=$"
str_i2c_r08:   .asciiz "08: "
str_i2c_r09:   .asciiz "09: "
str_i2c_c1hdr: .asciiz "REG $C1 (60B->$0106-$0141)"
str_i2c_lowhdr:.asciiz "REGS $00-$0F (1B READS)"
str_i2c_l00:   .asciiz "00: "
str_i2c_l08:   .asciiz "08: "
str_keys:      .asciiz "ST:DUMP 8M  A:RUN  B:PAGE"
str_hex_title: .asciiz "MASK ROM "
str_hex_lo:    .asciiz "$1000-$107F"
str_hex_hi:    .asciiz "$1080-$10FF"
