; VT369 hardware SD Write DMA ($4330-$4337), 4 KiB /MASKROM.BIN dumper,
; and 8 MiB SPI NOR /FLASH.BIN dumper with full read-back verification.

.include "dumper.inc"

.segment "CODE"

; ----------------------------------------------------------------------------
; Dump 4 KiB VT369 internal mask ROM ($1000-$1FFF) to /MASKROM.BIN
; ----------------------------------------------------------------------------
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

; ----------------------------------------------------------------------------
; Dump full 8 MiB SPI NOR flash (0x000000-0x7FFFFF) to /FLASH.BIN
; 128 x 64 KiB blocks = 1024 x 8 KiB banks = 16384 sectors of 512 bytes.
; ----------------------------------------------------------------------------
.proc dump_flash_8m
    lda #0
    sta res_fl_done
    sta res_fl_err
    sta res_fl_wsum+0
    sta res_fl_wsum+1
    sta res_fl_rsum+0
    sta res_fl_rsum+1

    ; Disarm sentinel flag so START cannot accidentally re-dump twice.
    sta res_flash_ok

    ; Disable PPU rendering for the entire dump + verify so scanline fetches
    ; never contend with VT369 SD DMA ($4330-$4347) or SPI NOR XIP reads.
    jsr ppu_off
    jsr install_flash_512_stub

    ; --- Pass 1: stream all 16,384 flash sectors -> /FLASH.BIN ---
    jsr load_flash_start_lba
    lda #0
    sta fb_base_lo
    sta fb_base_hi
    sta fl_blk
@wr_blk:
    lda #0                      ; phase 0 = WR
    jsr draw_flash_progress

    lda #8                      ; 8 x 8 KiB banks = 64 KiB
    sta fl_sub
@wr_bank:
    lda #0
    sta fl_sec                  ; 16 x 512-byte sectors per 8 KiB bank
@wr_sec:
    lda #0
    sta fb_src_lo
    lda fl_sec
    asl a
    clc
    adc #$80
    sta fb_src_hi
    jsr flash_stub_ram          ; copy 512 B from flash bank -> SD_DMA_BUF

    ; Fold 512 bytes into res_fl_wsum (Fletcher-16 mod 256).
    lda res_fl_wsum+0
    ldx res_fl_wsum+1
    jsr fold_512_buf
    sta res_fl_wsum+0
    stx res_fl_wsum+1

    jsr sd_write_sector
    bcc @wr_ok
    jsr inc_fl_err
@wr_ok:
    jsr inc_sd_lba
    inc fl_sec
    lda fl_sec
    cmp #16
    bne @wr_sec

    inc fb_base_lo
    bne @no_bhi
    inc fb_base_hi
@no_bhi:
    dec fl_sub
    bne @wr_bank

    inc fl_blk
    lda fl_blk
    cmp #128
    bne @wr_blk

    ; --- Pass 2: read back all 16,384 sectors from /FLASH.BIN & checksum ---
    jsr load_flash_start_lba
    lda #0
    sta fl_blk
@vf_blk:
    lda #1                      ; phase 1 = VF
    jsr draw_flash_progress

    lda #128                    ; 128 sectors = 64 KiB
    sta fl_sec
@vf_sec:
    jsr sd_read_sector
    bcc @vf_ok
    jsr inc_fl_err
    jmp @vf_next
@vf_ok:
    lda res_fl_rsum+0
    ldx res_fl_rsum+1
    jsr fold_512_buf
    sta res_fl_rsum+0
    stx res_fl_rsum+1
@vf_next:
    jsr inc_sd_lba
    dec fl_sec
    bne @vf_sec

    inc fl_blk
    lda fl_blk
    cmp #128
    bne @vf_blk

    ; Verify zero DMA errors and identical write/read Fletcher-16 checksums.
    lda res_fl_err
    bne @fail
    lda res_fl_wsum+0
    cmp res_fl_rsum+0
    bne @fail
    lda res_fl_wsum+1
    cmp res_fl_rsum+1
    bne @fail
    lda #1
    sta res_fl_done
    jmp @restore
@fail:
    lda #2
    sta res_fl_done
@restore:
    lda #$02                    ; restore normal dark-blue UI backdrop
    jmp set_backdrop
.endproc

; Fold 512 bytes in SD_DMA_BUF ($7A00-$7BFF) into Fletcher-16 (A=sum0, X=sum1).
; Returns updated A=sum0, X=sum1.
.proc fold_512_buf
    stx tmp1                    ; tmp1 = sum1
    ldy #0
@p0:
    clc
    adc SD_DMA_BUF,y
    sta tmp0                    ; save sum0
    clc
    adc tmp1
    sta tmp1
    lda tmp0
    iny
    bne @p0
@p1:
    clc
    adc SD_DMA_BUF+$100,y
    sta tmp0
    clc
    adc tmp1
    sta tmp1
    lda tmp0
    iny
    bne @p1
    ldx tmp1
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
    dec res_wr_err
@ok:
    rts
.endproc

.proc inc_fl_err
    inc res_fl_err
    bne @ok
    dec res_fl_err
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

; Set sd_lba = slot_flash_lba.
.proc load_flash_start_lba
    ldx #3
@cp:
    lda slot_flash_lba,x
    sta sd_lba,x
    dex
    bpl @cp
    rts
.endproc

; Increment 32-bit sd_lba by 1.
.proc inc_sd_lba
    inc sd_lba+0
    bne @done
    inc sd_lba+1
    bne @done
    inc sd_lba+2
    bne @done
    inc sd_lba+3
@done:
    rts
.endproc

; Write 512 bytes from SD_DMA_BUF ($7A00) to sd_lba via $4330-$4337.
; Polls confirmed VT_SD_DMA_STAT bit 0 ($01) and VT_SD_STAT bit 0 (busy).
; Returns C=0 on success, C=1 on timeout.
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
    sta VT_SD_WR_RAM_LO
    lda #>SD_DMA_BUF
    sta VT_SD_WR_RAM_HI
    lda #$00
    sta VT_SD_WR_CFG0
    sta VT_SD_WR_CFG1
    lda sd_arg+0
    sta VT_SD_WR_LBA0
    lda sd_arg+1
    sta VT_SD_WR_LBA1
    lda sd_arg+2
    sta VT_SD_WR_LBA2
    ; Bounded sync on VT_PPU_SYNC (matching sd_read_sector).
    ldx #0
@sync:
    lda VT_PPU_SYNC
    cmp #VT_PPU_SYNC_HI
    bcs @kick
    cmp #VT_PPU_SYNC_LO
    bcc @kick
    dex
    bne @sync
@kick:
    lda sd_arg+3
    sta VT_SD_WR_LBA3

    ; Poll confirmed VT_SD_DMA_STAT bit 0 (bounded ~180 ms for SD card wear leveling).
    lda #$80
    sta tmp0
    ldx #0
@wait:
    lda VT_SD_DMA_STAT
    and #VT_SD_DMA_DONE
    bne @got_431c
    dex
    bne @wait
    dec tmp0
    bne @wait
    sec
    rts
@got_431c:
    lda #VT_SD_DMA_DONE
    sta VT_SD_DMA_STAT
    ora res_wr_431c
    sta res_wr_431c
    lda VT_SD_431D
    ora res_wr_431d
    sta res_wr_431d

    ; Wait for SD controller busy flag (VT_SD_STAT bit 0) to clear.
    lda #$40
    sta tmp0
    ldx #0
@busy:
    lda VT_SD_STAT
    and #VT_SD_BUSY
    beq @ok
    dex
    bne @busy
    dec tmp0
    bne @busy
@ok:
    clc
    rts
.endproc
