; VT369 hardware SD Write DMA ($4330-$4337) and 4 KiB /MASKROM.BIN dumper.
; Writes ONLY to the 8 pre-allocated sectors at slot_mask_lba..slot_mask_lba+7
; after MBR ($55/$AA) and the MASKROM sentinel have been verified.

.include "dumper.inc"

.segment "CODE"

; Write all 8 sectors (4096 bytes) of $1000-$1FFF to /MASKROM.BIN, then read
; all 8 sectors back via $4340-$4347 and verify byte-for-byte + Fletcher-16.
.proc dump_mask_rom
    lda #0
    sta res_wr_ok
    sta res_wr_err
    sta res_wr_sum+0
    sta res_wr_sum+1
    sta res_wr_431c
    sta res_wr_431d

    ; Safety interlock: only write if MBR and fresh MASKROM sentinel matched.
    lda res_mbr_ok
    bne @chk_mask
    rts
@chk_mask:
    lda res_mask_ok
    bne @start
    rts
@start:

    ; --- Pass 1: write 8 sectors ($1000-$1FFF) to slot_mask_lba + 0..7 ---
    lda #0
    sta hex_off                 ; sector index 0..7
@wr_loop:
    ; Copy 512 bytes from ($1000 + hex_off * $200) to SD_DMA_BUF ($7A00-$7BFF).
    lda #0
    sta ptr_lo
    lda hex_off
    asl a
    clc
    adc #$10
    sta ptr_hi

    ldy #0
@cp_lo:
    lda (ptr_lo),y
    sta SD_DMA_BUF,y
    iny
    bne @cp_lo
    inc ptr_hi
@cp_hi:
    lda (ptr_lo),y
    sta SD_DMA_BUF+$100,y
    iny
    bne @cp_hi

    jsr load_mask_sector_lba
    jsr sd_write_sector

    inc hex_off
    lda hex_off
    cmp #8
    bne @wr_loop

    ; --- Pass 2: read back all 8 sectors and verify every byte + checksum ---
    lda #0
    sta hex_off
@rd_loop:
    ; Clear SD_DMA_BUF before reading back from card.
    lda #0
    tax
@clr_buf:
    sta SD_DMA_BUF,x
    sta SD_DMA_BUF+$100,x
    inx
    bne @clr_buf

    jsr load_mask_sector_lba
    jsr sd_read_sector
    bcc @verify_sec
    jsr inc_wr_err
    jmp @rd_next

@verify_sec:
    lda #0
    sta ptr_lo
    lda hex_off
    asl a
    clc
    adc #$10
    sta ptr_hi

    ldy #0
@v_lo:
    lda SD_DMA_BUF,y
    jsr fold_and_cmp
    iny
    bne @v_lo
    inc ptr_hi
@v_hi:
    lda SD_DMA_BUF+$100,y
    jsr fold_and_cmp
    iny
    bne @v_hi

@rd_next:
    inc hex_off
    lda hex_off
    cmp #8
    bne @rd_loop

    ; Mark OK only if zero mismatches and checksum equals probe_mask_rom.
    lda res_wr_err
    bne @exit
    lda res_wr_sum+0
    cmp res_mask_sum+0
    bne @exit
    lda res_wr_sum+1
    cmp res_mask_sum+1
    bne @exit
    lda #1
    sta res_wr_ok
@exit:
    rts
.endproc

; Fold byte A into res_wr_sum (Fletcher-16 mod 256) and compare to (ptr_lo),y.
.proc fold_and_cmp
    pha
    clc
    adc res_wr_sum+0
    sta res_wr_sum+0
    clc
    adc res_wr_sum+1
    sta res_wr_sum+1
    pla
    cmp (ptr_lo),y
    beq @match
    jsr inc_wr_err
@match:
    rts
.endproc

.proc inc_wr_err
    inc res_wr_err
    bne @ok
    dec res_wr_err              ; saturate at $FF
@ok:
    rts
.endproc

; Set sd_lba = slot_mask_lba + hex_off (0..7).
.proc load_mask_sector_lba
    clc
    lda slot_mask_lba+0
    adc hex_off
    sta sd_lba+0
    lda slot_mask_lba+1
    adc #0
    sta sd_lba+1
    lda slot_mask_lba+2
    adc #0
    sta sd_lba+2
    lda slot_mask_lba+3
    adc #0
    sta sd_lba+3
    rts
.endproc

; Write 512 bytes from SD_DMA_BUF ($7A00) to sd_lba via $4330-$4337.
; Snapshots observed VT_SD_431C and VT_SD_431D bits for tuning 8 MiB dumps.
.proc sd_write_sector
    lda sd_is_sdhc
    bne @sdhc
    lda #0
    sta sd_arg+0
    lda sd_lba+0
    asl a
    sta sd_arg+1
    lda sd_lba+1
    rol a
    sta sd_arg+2
    lda sd_lba+2
    rol a
    sta sd_arg+3
    jmp @dma
@sdhc:
    ldx #3
@cp:
    lda sd_lba,x
    sta sd_arg,x
    dex
    bpl @cp
@dma:
    lda #<SD_DMA_BUF
    sta VT_DMA_WR_4330
    lda #>SD_DMA_BUF
    sta VT_DMA_WR_4331
    lda #$00
    sta VT_DMA_WR_4332
    sta VT_DMA_WR_4333
    lda sd_arg+0
    sta VT_DMA_WR_4334
    lda sd_arg+1
    sta VT_DMA_WR_4335
    lda sd_arg+2
    sta VT_DMA_WR_4336
    ; Bounded sync on VT_PPU_2030 (matching sd_read_sector).
    ldx #0
@sync:
    lda VT_PPU_2030
    cmp #$80
    bcs @kick
    cmp #$39
    bcc @kick
    dex
    bne @sync
@kick:
    lda sd_arg+3
    sta VT_DMA_WR_4337

    ; Poll VT_SD_431C (any bit) for up to ~135 ms and record observed flags.
    lda #$60
    sta tmp0
    ldx #0
@wait:
    lda VT_SD_431C
    bne @got_431c
    dex
    bne @wait
    dec tmp0
    bne @wait
    jmp @snap_d
@got_431c:
    sta VT_SD_431C              ; ack status bits
    ora res_wr_431c
    sta res_wr_431c
@snap_d:
    lda VT_SD_431D
    ora res_wr_431d
    sta res_wr_431d

    ; Bounded wait for VT_SD_STAT0 bit 0 clear + brief card-programming settle.
    lda #$20
    sta tmp0
    ldx #0
@busy:
    lda VT_SD_STAT0
    and #$01
    beq @settle
    dex
    bne @busy
    dec tmp0
    bne @busy
@settle:
    lda #$28
    sta tmp0
    ldx #0
@dly:
    dex
    bne @dly
    dec tmp0
    bne @dly
    clc
    rts
.endproc
