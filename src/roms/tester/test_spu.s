; Test 8: VT3xx SPU shared RAM ($4800-$4FFF), boot ($4162/$411E), private RAM
; size (2 KiB vs 6 KiB), SPU ROM, custom opcodes, sample timer IRQ, and DAC.
; Controls: A=toggle DAC tone, L/R=cycle $4162, SELECT=cycle $411E, B=menu.

.include "tester.inc"

; Main-CPU addresses of spu_probe.s shared RAM mailbox ($4900-$4915)
CPU_MB_MAGIC   = VT_SPU_RAM + $100
CPU_MB_PRAM    = VT_SPU_RAM + $104
CPU_MB_SROM    = VT_SPU_RAM + $108
CPU_MB_OP_PHX  = VT_SPU_RAM + $10C
CPU_MB_OP_DBK  = VT_SPU_RAM + $10D
CPU_MB_EXTDATA = VT_SPU_RAM + $10E
CPU_MB_IRQ_CNT = VT_SPU_RAM + $110
CPU_MB_HB_CNT  = VT_SPU_RAM + $112
CPU_MB_CMD     = VT_SPU_RAM + $114

SPU_CTRL_CNT   = 4
SPU_411E_CNT   = 3
SPU_LIVE_ROWS  = 8              ; must be a power of two

.segment "BSS"
spu_shram_ok:   .res 1          ; 1 if $4800/$4FEF shared RAM R/W passed
spu_shram_rd:   .res 2          ; readback from $4800 and $4FEF
spu_tone_on:    .res 1          ; 0=off, 1=on
spu_live_row:   .res 1          ; last refreshed live row

.segment "TEST_CODE"

.proc run_test_spu
    lda #0
    sta spu_ctrl_idx            ; index 0 -> $0D (VT_SPU_RUN)
    sta spu_411e_idx            ; index 0 -> $00
    sta spu_tone_on
    sta spu_live_row

    jsr boot_spu_probe
    jsr draw_spu_page

@loop:
    jsr wait_vblank
    jsr update_spu_live
    jsr read_pad
    lda pad_new
    and #BUTTON_B
    bne @exit

    lda pad_new
    and #BUTTON_A
    beq @chk_right
    lda spu_tone_on
    eor #$01
    sta spu_tone_on
    sta CPU_MB_CMD
    jmp @loop

@chk_right:
    lda pad_new
    and #BUTTON_RIGHT
    beq @chk_left
    inc spu_ctrl_idx
    lda spu_ctrl_idx
    cmp #SPU_CTRL_CNT
    bcc @reboot
    lda #0
    sta spu_ctrl_idx
    jmp @reboot

@chk_left:
    lda pad_new
    and #BUTTON_LEFT
    beq @chk_sel
    dec spu_ctrl_idx
    bpl @reboot
    lda #(SPU_CTRL_CNT - 1)
    sta spu_ctrl_idx
    jmp @reboot

@chk_sel:
    lda pad_new
    and #BUTTON_SELECT
    beq @loop
    inc spu_411e_idx
    lda spu_411e_idx
    cmp #SPU_411E_CNT
    bcc @reboot
    lda #0
    sta spu_411e_idx

@reboot:
    jsr boot_spu_probe
    jmp @loop

@exit:
    lda #VT_SPU_HOLD_RESET
    sta VT_SPU_CTRL
    lda #0
    sta VT_EXT_ROM_BANK
    rts
.endproc

; Hold SPU in reset, test $4800-$4FFF R/W, load spu_probe.bin + vectors, start.
.proc boot_spu_probe
    lda #VT_SPU_HOLD_RESET
    sta VT_SPU_CTRL
    lda #0
    sta spu_shram_ok

    ; Test shared RAM R/W at $4800 and $4FEF.
    lda #$A5
    sta VT_SPU_RAM
    lda #$5A
    sta VT_SPU_RAM + $7EF
    lda VT_SPU_RAM
    sta spu_shram_rd+0
    lda VT_SPU_RAM + $7EF
    sta spu_shram_rd+1
    cmp #$5A
    bne @copy
    lda spu_shram_rd+0
    cmp #$A5
    bne @copy
    lda #1
    sta spu_shram_ok

@copy:
    ; Clear mailbox ($4900-$4915) before copying payload.
    lda #0
    ldx #0
@clr_mb:
    sta CPU_MB_MAGIC,x
    inx
    cpx #$16
    bne @clr_mb
    lda spu_tone_on
    sta CPU_MB_CMD

    ; Copy assembled SPU payload to $4800 (SPU $1800).
    ldx #0
@cp:
    lda spu_probe_bin,x
    sta VT_SPU_RAM,x
    inx
    cpx #<(spu_probe_end - spu_probe_bin) ; spu.cfg caps the payload at 255 bytes
    bne @cp

    ; Set SPU vectors in shared RAM ($4FF8-$4FFD -> SPU $FFFA-$FFFF).
    lda #$03                    ; IRQ -> $1803 (entry_irq)
    sta VT_SPU_VEC_IRQ+0
    lda #$18
    sta VT_SPU_VEC_IRQ+1
    lda #$06                    ; NMI -> $1806 (entry_nmi)
    sta VT_SPU_VEC_NMI+0
    lda #$18
    sta VT_SPU_VEC_NMI+1
    lda #$00                    ; RESET -> $1800 (entry_reset)
    sta VT_SPU_VEC_RESET+0
    lda #$18
    sta VT_SPU_VEC_RESET+1

    ; Apply selected $411E and $4162 values.
    ldx spu_411e_idx
    lda spu_411e_tbl,x
    sta VT_EXT_ROM_BANK
    ldx spu_ctrl_idx
    lda spu_ctrl_tbl,x
    sta VT_SPU_CTRL
    rts
.endproc

.proc draw_spu_page
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_spu_title
    PRINT_STR 3, 2, str_spu_rule

    PRINT_STR 5, 2, str_shram
    PRINT_STR 6, 2, str_regs
    PRINT_STR 8, 2, str_magic
    PRINT_STR 9, 2, str_hb
    PRINT_STR 11, 2, str_pram
    PRINT_STR 12, 3, str_pram_hint
    PRINT_STR 14, 2, str_srom
    PRINT_STR 15, 2, str_ops
    PRINT_STR 16, 3, str_ops_hint
    PRINT_STR 18, 2, str_tone

    PRINT_STR 22, 2, str_spu_rule
    PRINT_STR 23, 2, str_spu_k1
    PRINT_STR 24, 2, str_spu_k2
    lda #(SPU_LIVE_ROWS - 1)
    sta spu_live_row
@rows:
    jsr draw_spu_row
    dec spu_live_row
    lda spu_live_row
    bpl @rows
    jmp ppu_on
.endproc

; Refresh one live row per call. A full refresh takes longer than one vblank.
.proc update_spu_live
    inc spu_live_row
    lda spu_live_row
    and #(SPU_LIVE_ROWS - 1)
    jsr draw_spu_row
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    rts
.endproc

; Draw live row A (0..SPU_LIVE_ROWS-1).
.proc draw_spu_row
    asl a
    tax
    lda spu_row_vec+1,x
    pha
    lda spu_row_vec,x
    pha
    rts
.endproc

; Shared RAM status + readback
.proc spu_row_shram
    ldy #5
    ldx #16
    jsr set_cursor
    lda spu_shram_ok
    jsr print_pass_fail
    lda #' '
    jsr putc
    lda spu_shram_rd+0
    jsr print_hex
    lda spu_shram_rd+1
    jmp print_hex
.endproc

; Active $4162 and $411E
.proc spu_row_regs
    ldy #6
    ldx #9
    jsr set_cursor
    ldx spu_ctrl_idx
    lda spu_ctrl_tbl,x
    jsr print_hex
    ldy #6
    ldx #21
    jsr set_cursor
    ldx spu_411e_idx
    lda spu_411e_tbl,x
    jmp print_hex
.endproc

; Magic (4 raw bytes: 53505521 = "SPU!")
.proc spu_row_magic
    ldy #8
    ldx #15
    jsr set_cursor
    SET_PTR CPU_MB_MAGIC
    jmp print_4raw
.endproc

; Heartbeat & timer IRQ 16-bit counters
.proc spu_row_counters
    ldy #9
    ldx #5
    jsr set_cursor
    lda CPU_MB_HB_CNT+1
    ldx CPU_MB_HB_CNT+0
    jsr print_hex16
    ldy #9
    ldx #17
    jsr set_cursor
    lda CPU_MB_IRQ_CNT+1
    ldx CPU_MB_IRQ_CNT+0
    jmp print_hex16
.endproc

; Private RAM probe (11223344=6K, 33333344=2K)
.proc spu_row_pram
    ldy #11
    ldx #15
    jsr set_cursor
    SET_PTR CPU_MB_PRAM
    jmp print_4raw
.endproc

; On-die SPU ROM $4000-$4003
.proc spu_row_srom
    ldy #14
    ldx #15
    jsr set_cursor
    SET_PTR CPU_MB_SROM
    jmp print_4raw
.endproc

; Custom opcodes (PHX=$A5, DBK=$07, EXTDATA="BN")
.proc spu_row_ops
    ldy #15
    ldx #15
    jsr set_cursor
    SET_PTR CPU_MB_OP_PHX
    jmp print_4raw
.endproc

; DAC tone status
.proc spu_row_tone
    ldy #18
    ldx #15
    jsr set_cursor
    lda spu_tone_on
    beq @off
    PUTS_ADDR str_on
    rts
@off:
    PUTS_ADDR str_off
    rts
.endproc

.segment "RODATA"                ; PRG_HI: TEST_RODATA in PRG_LO is full
spu_probe_bin:
    .incbin "spu_probe.bin"
spu_probe_end:

spu_row_vec:
    .word spu_row_shram - 1, spu_row_regs - 1, spu_row_magic - 1, spu_row_counters - 1
    .word spu_row_pram - 1, spu_row_srom - 1, spu_row_ops - 1, spu_row_tone - 1

spu_ctrl_tbl:  .byte VT_SPU_RUN, $01, $0F, VT_SPU_HOLD_RESET
spu_411e_tbl:  .byte $00, $01, $80

str_spu_title: .asciiz "TEST 8: VT3XX SPU ($4162)"
str_spu_rule:  .asciiz "----------------------------"
str_shram:     .asciiz "$4800 SHRAM : "
str_regs:      .asciiz "$4162=$     $411E=$"
str_magic:     .asciiz "MAGIC(SPU!): "
str_hb:        .asciiz "HB:        IRQ: "
str_pram:      .asciiz "PRIV RAM   : "
str_pram_hint: .asciiz "(11223344=6K 33333344=2K)"
str_srom:      .asciiz "SPU $4000  : "
str_ops:       .asciiz "PHX/DBK/EX : "
str_ops_hint:  .asciiz "(EXPECT A507424E)"
str_tone:      .asciiz "DAC TONE   : "
str_on:        .asciiz "ON "
str_off:       .asciiz "OFF"
str_spu_k1:    .asciiz "A:TONE L/R:$4162 SEL:$411E"
str_spu_k2:    .asciiz "B:RESET SPU & MENU"
