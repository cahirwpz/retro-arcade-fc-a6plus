; Read-only VT36x SD/MMC host driver and card/sentinel verification probe.

.include "dumper.inc"

CMD_GO_IDLE    = 0
CMD_SEND_IF    = 1
CMD_APP        = 2
CMD_ACMD41     = 3
CMD_ALL_CID    = 4
CMD_SEND_RCA   = 5
CMD_SELECT     = 6
CMD_SET_BLKLEN = 7
CMD_ACMD6      = 8

.segment "CODE"

; ----------------------------------------------------------------------------
; Probe 3: Read-only SD/MMC init + MBR / sentinel verification
; ----------------------------------------------------------------------------
.proc probe_sd_card
    lda #0
    sta sd_is_sdhc
    sta sd_err_step
    sta res_pre_mbr
    sta res_sd_stat
    sta res_mbr_ok
    sta res_mask_ok
    sta res_flash_ok

    ; Unlock VT36x extended peripherals + WRAM ($6000-$7FFF), matching
    ; bank_3e:ldr_main ($D770) before SD/DMA access.
    lda #VT_CPU_FULL
    sta VT_CPU_CTRL
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    lda VT_PERIPH_MUX
    ora #VT_MUX_DMA_EN
    sta VT_PERIPH_MUX

    ; Pre-check: try reading LBA 0 into $7A00 using the loader's live SD state
    ; (LBA 0 arg is 0x00000000 on both SDHC and SDSC).
    lda #0
    sta SD_DMA_BUF+$1FE
    sta SD_DMA_BUF+$1FF
    sta sd_lba+0
    sta sd_lba+1
    sta sd_lba+2
    sta sd_lba+3
    jsr sd_read_sector
    bcs @do_init
    lda SD_DMA_BUF+$1FE
    cmp #$55
    bne @do_init
    lda SD_DMA_BUF+$1FF
    cmp #$AA
    bne @do_init
    lda #1
    sta res_pre_mbr
    sta res_mbr_ok
    ldx #3
@cp_pre_p1:
    lda SD_DMA_BUF+$1C6,x
    sta res_mbr_p1,x
    dex
    bpl @cp_pre_p1
    ; Card is already live: verify /MASKROM.BIN & /FLASH.BIN assuming SDHC first.
    lda #1
    sta sd_is_sdhc
    lda #0
    jsr verify_slot_sentinel
    lda #1
    jsr verify_slot_sentinel
    ; If neither matched as SDHC, retry once as SDSC (byte addressing).
    lda res_mask_ok
    ora res_flash_ok
    bne @done
    lda #0
    sta sd_is_sdhc
    jsr verify_slot_sentinel
    lda #1
    jsr verify_slot_sentinel
    rts

@do_init:
    jsr sd_init
    lda sd_err_step
    beq @init_ok
    lda VT_SD_CMD_STAT
    sta res_sd_stat
    rts
@init_ok:
    ; 1) Read LBA 0 (MBR) and check $55/$AA + partition 1 start LBA.
    lda #0
    sta SD_DMA_BUF+$1FE
    sta SD_DMA_BUF+$1FF
    sta sd_lba+0
    sta sd_lba+1
    sta sd_lba+2
    sta sd_lba+3
    jsr sd_read_sector
    bcs @slots
    lda SD_DMA_BUF+$1FE
    cmp #$55
    bne @slots
    lda SD_DMA_BUF+$1FF
    cmp #$AA
    bne @slots
    lda #1
    sta res_mbr_ok
    ldx #3
@cp_p1:
    lda SD_DMA_BUF+$1C6,x
    sta res_mbr_p1,x
    dex
    bpl @cp_p1

@slots:
    ; 2) Verify /MASKROM.BIN (slot 0) and /FLASH.BIN (slot 1) sector 0 sentinels.
    lda #0
    jsr verify_slot_sentinel
    lda #1
    jsr verify_slot_sentinel
@done:
    rts
.endproc

; Read and verify sector 0 of dump slot A (0=MASK, 1=FLASH).
.proc verify_slot_sentinel
    sta tmp1
    tax
    lda slot_lba_lo,x
    sta ptr_lo
    lda slot_lba_hi,x
    sta ptr_hi
    ldy #3
@ld_lba:
    lda (ptr_lo),y
    sta sd_lba,y
    dey
    bpl @ld_lba

    jsr sd_read_sector
    bcs @done

    ldx tmp1
    lda slot_raw_lo,x
    sta ptr_lo
    lda slot_raw_hi,x
    sta ptr_hi
    ldy #3
@cp_raw:
    lda SD_DMA_BUF,y
    sta (ptr_lo),y
    dey
    bpl @cp_raw

    ldx tmp1
    lda slot_sent_lo,x
    sta ptr_lo
    lda slot_sent_hi,x
    sta ptr_hi
    ldy #15
@cmp_sent:
    lda SD_DMA_BUF,y
    cmp (ptr_lo),y
    bne @done
    dey
    bpl @cmp_sent

    ldx tmp1
    lda slot_lba_lo,x
    sta ptr_lo
    lda slot_lba_hi,x
    sta ptr_hi
    ldy #3
@cmp_lba:
    lda SD_DMA_BUF+16,y
    cmp (ptr_lo),y
    bne @done
    dey
    bpl @cmp_lba

    ldx tmp1
    lda slot_ok_lo,x
    sta ptr_lo
    lda slot_ok_hi,x
    sta ptr_hi
    ldy #0
    lda #1
    sta (ptr_lo),y
@done:
    rts
.endproc

; Initialize VT36x SD/MMC host (matching bank_3d:$AE00-$AF6D, read-only).
; Sets sd_err_step = 0 on success, or failing step 1..9 on timeout/error.
.proc sd_init
    ; Pin-mux Port B bits 2-5 and Port F bits 4-5 to SD/MMC controller.
    lda VT_GPIO_B_DIR
    ora #VT_PB_SD_MASK
    sta VT_GPIO_B_DIR
    lda VT_PINMUX_B
    ora #VT_PB_SD_MASK
    sta VT_PINMUX_B
    lda VT_GPIO_F_DIR
    ora #VT_PF_SD_MASK
    sta VT_GPIO_F_DIR
    lda VT_PINMUX_F
    ora #VT_PF_SD_MASK
    sta VT_PINMUX_F
    lda VT_PERIPH_MUX
    and #<(~VT_MUX_I2C_HW)
    ora #VT_MUX_SD_EN
    sta VT_PERIPH_MUX

    ; Slow init clock + reset 4-bit/HS mode back to cold-boot defaults.
    lda #$00
    sta VT_SD_BUS_WIDTH
    lda #VT_SD_CLK_INIT
    sta VT_SD_CLK_DIV
    lda VT_SD_MODE
    and #<(~VT_SD_MODE_MASK)
    ora #VT_SD_MODE_INIT
    sta VT_SD_MODE
    lda #VT_SD_RESET
    sta VT_SD_RST_CTRL
    lda #$FF
    sta VT_SD_TMO_LO
    lda #$EF
    sta VT_SD_TMO_HI
    lda #$00
    sta VT_SD_RST_CTRL
    jsr sd_delay

    lda #0
    sta sd_err_step

    ; Step 1: CMD0 (GO_IDLE_STATE)
    inc sd_err_step
    lda #CMD_GO_IDLE
    clc
    jsr sd_send_cmd
    bcs @fail

    ; Step 2: CMD8 (SEND_IF_COND) — abort on $4327 bit 7 or timeout (bank_3d:$AE83)
    inc sd_err_step
    lda #CMD_SEND_IF
    jsr sd_send_cmd_strict
    bcs @fail

    ; Step 3: ACMD41 loop (1536 retries ~= 0.77s, matching bank_3d:$AEA9 16-bit loop)
    inc sd_err_step
    lda #6
    sta tmp1
    lda #0
    sta tmp3
@acmd41:
    jsr sd_delay
    lda #CMD_APP
    clc
    jsr sd_send_cmd
    bcs @fail
    lda #CMD_ACMD41
    clc
    jsr sd_send_cmd
    bcs @fail
    jsr sd_drain_resp
    bmi @ready
    dec tmp3
    bne @acmd41
    dec tmp1
    bne @acmd41
@fail:
    rts

@ready:
    and #VT_SD_OCR_CCS          ; CCS bit 6 -> SDHC/SDXC block addressing
    beq @not_sdhc
    lda #1
    sta sd_is_sdhc
@not_sdhc:
    ; Step 4: CMD2 (ALL_SEND_CID)
    inc sd_err_step
    lda #CMD_ALL_CID
    clc
    jsr sd_send_cmd
    bcs @fail
    jsr sd_drain_resp

    ; Step 5: CMD3 (SEND_RELATIVE_ADDR)
    inc sd_err_step
    lda #CMD_SEND_RCA
    clc
    jsr sd_send_cmd
    bcs @fail
    lda VT_SD_RESP0
    lda VT_SD_RESP1
    lda VT_SD_RESP2
    sta sd_rca_lo
    lda VT_SD_RESP3
    sta sd_rca_hi

    ; Switch to high-speed 4-bit clock ($4213=$5A, $431F, $431E=$01).
    lda #VT_SD_CLK_HS
    sta VT_SD_CLK_DIV
    lda VT_SD_MODE
    and #<(~VT_SD_MODE_MASK)
    ora #VT_SD_MODE_HS
    sta VT_SD_MODE
    lda #VT_SD_4BIT_HS
    sta VT_SD_BUS_WIDTH
    lda VT_SD_BUS_WIDTH

    ; Step 6: CMD7 (SELECT_CARD, RCA)
    inc sd_err_step
    lda #CMD_SELECT
    sec
    jsr sd_send_cmd
    bcs @fail

    ; Step 7: CMD16 (SET_BLOCKLEN = 512)
    inc sd_err_step
    lda #CMD_SET_BLKLEN
    clc
    jsr sd_send_cmd
    bcs @fail

    ; Step 8: CMD55 (APP_CMD, RCA)
    inc sd_err_step
    lda #CMD_APP
    sec
    jsr sd_send_cmd
    bcs @fail

    ; Step 9: ACMD6 (SET_BUS_WIDTH = 4-bit)
    inc sd_err_step
    lda #CMD_ACMD6
    clc
    jsr sd_send_cmd
    bcs @fail
    jsr sd_drain_resp

    lda #0
    sta sd_err_step
    rts
.endproc

; Drain 4 response bytes; returns VT_SD_RESP3 in A with N/Z flags set.
.proc sd_drain_resp
    lda VT_SD_RESP0
    lda VT_SD_RESP1
    lda VT_SD_RESP2
    lda VT_SD_RESP3
    rts
.endproc

.proc sd_delay
    ldx #$80
@loop:
    nop
    dex
    bne @loop
    rts
.endproc

; Load 6-byte descriptor #A into $4310-$4315 (C=1 substitutes RCA in ARG2/ARG3).
.proc sd_load_cmd
    php
    asl a
    sta tmp2
    asl a
    clc
    adc tmp2
    tax
    lda sd_cmd_tbl+0,x
    sta VT_SD_CMD
    lda sd_cmd_tbl+1,x
    sta VT_SD_CTRL
    lda sd_cmd_tbl+2,x
    sta VT_SD_ARG0
    lda sd_cmd_tbl+3,x
    sta VT_SD_ARG1
    plp
    bcs @use_rca
    lda sd_cmd_tbl+4,x
    sta VT_SD_ARG2
    lda sd_cmd_tbl+5,x
    sta VT_SD_ARG3
    rts
@use_rca:
    lda sd_rca_lo
    sta VT_SD_ARG2
    lda sd_rca_hi
    sta VT_SD_ARG3
    rts
.endproc

; Send command #A matching bank_3d:$AD7A/$ADBD:
;   C=0 -> wait $4326 bit 0 first, clear $4328 on $4327 bit 7 and continue.
;   C=1 -> RCA args, poll $4327 bit 7 / $4326 bit 0, clear $4328 and continue.
; Returns C=1 only on poll timeout.
.proc sd_send_cmd
    php
    jsr sd_load_cmd
    plp
    bcs @poll_rca
    lda #$20
    sta tmp0
    ldx #0
@wait_done:
    lda VT_SD_CMD_STAT
    and #VT_SD_CMD_DONE
    bne @done_chk
    dex
    bne @wait_done
    dec tmp0
    bne @wait_done
    sec
    rts
@done_chk:
    lda VT_SD_ERR_STAT
    and #VT_SD_CMD_ERR
    beq @ok
    lda VT_SD_ERR_CODE
@ok:
    clc
    rts

@poll_rca:
    lda #$20
    sta tmp0
    ldx #0
@wait_rca:
    lda VT_SD_CMD_STAT
    tay
    lda VT_SD_ERR_STAT
    and #VT_SD_CMD_ERR
    bne @rca_err
    tya
    and #VT_SD_CMD_DONE
    bne @ok
    dex
    bne @wait_rca
    dec tmp0
    bne @wait_rca
    sec
    rts
@rca_err:
    lda VT_SD_ERR_CODE
    clc
    rts
.endproc

; Send table command #A and return C=1 on $4327 bit 7 OR timeout (CMD8).
.proc sd_send_cmd_strict
    clc
    jsr sd_load_cmd
    lda #$20
    sta tmp0
    ldx #0
@loop:
    lda VT_SD_CMD_STAT
    tay
    lda VT_SD_ERR_STAT
    and #VT_SD_CMD_ERR
    bne @err
    tya
    and #VT_SD_CMD_DONE
    bne @ok
    dex
    bne @loop
    dec tmp0
    bne @loop
@err:
    lda VT_SD_ERR_CODE
    sec
    rts
@ok:
    clc
    rts
.endproc

; Read 512-byte sector at sd_lba[0..3] into SD_DMA_BUF ($7A00) via $4340-$4347.
; Returns C=0 on success, C=1 on timeout.
.proc sd_read_sector
    lda sd_is_sdhc
    bne @sdhc
    ; SDSC: byte address = LBA << 9.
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
    sta VT_SD_RD_RAM_LO
    lda #>SD_DMA_BUF
    sta VT_SD_RD_RAM_HI
    lda #$00
    sta VT_SD_RD_CFG0
    sta VT_SD_RD_CFG1
    lda sd_arg+0
    sta VT_SD_RD_LBA0
    lda sd_arg+1
    sta VT_SD_RD_LBA1
    lda sd_arg+2
    sta VT_SD_RD_LBA2
    ; Bounded sync on VT_PPU_SYNC (matching ram_0800:$0F05).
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
    sta VT_SD_RD_LBA3
    ; Bounded poll on VT_SD_DMA_STAT bit 0.
    lda #$40
    sta tmp0
    ldx #0
@wait:
    lda VT_SD_DMA_STAT
    and #VT_SD_DMA_DONE
    bne @done
    dex
    bne @wait
    dec tmp0
    bne @wait
    sec
    rts
@done:
    lda #VT_SD_DMA_DONE
    sta VT_SD_DMA_STAT
    clc
    rts
.endproc

.segment "RODATA"

; Slot verification pointer tables (index 0 = /MASKROM.BIN, 1 = /FLASH.BIN).
slot_lba_lo:  .byte <slot_mask_lba, <slot_flash_lba
slot_lba_hi:  .byte >slot_mask_lba, >slot_flash_lba
slot_sent_lo: .byte <mask_sentinel, <flash_sentinel
slot_sent_hi: .byte >mask_sentinel, >flash_sentinel
slot_raw_lo:  .byte <res_mask_raw,  <res_flash_raw
slot_raw_hi:  .byte >res_mask_raw,  >res_flash_raw
slot_ok_lo:   .byte <res_mask_ok,   <res_flash_ok
slot_ok_hi:   .byte >res_mask_ok,   >res_flash_ok

; Flat 6-byte SD/MMC command descriptors (matching bank_3d:$AD2E-$AD79, RO).
sd_cmd_tbl:
    .byte $00, $00, $00, $00, $00, $00  ; 0: CMD0
    .byte $0A, $08, $AA, $01, $00, $00  ; 1: CMD8
    .byte $1A, $37, $00, $00, $00, $00  ; 2: CMD55 (RCA substituted when C=1)
    .byte $02, $29, $00, $80, $FF, $40  ; 3: ACMD41
    .byte $01, $02, $00, $00, $00, $00  ; 4: CMD2
    .byte $1A, $03, $00, $00, $00, $00  ; 5: CMD3
    .byte $12, $07, $00, $00, $00, $00  ; 6: CMD7  (RCA substituted when C=1)
    .byte $1A, $10, $00, $02, $00, $00  ; 7: CMD16
    .byte $1A, $06, $02, $00, $00, $00  ; 8: ACMD6
