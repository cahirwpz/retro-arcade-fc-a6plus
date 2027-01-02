; Test 14: scanline IRQ ($4101-$4104), clocked by PPU A12 or by HSYNC ($410B b7).
; VT_PPU_SYNC tells on which lines the IRQs come after different handler writes. Only
; a write to VT_IRQ_LATCH restarts the counter; otherwise every later line gives one.

.include "tester.inc"

SLED         = DMA_BUF          ; 253 NOPs and a jump, in RAM
CTRL_IRQ     = CTRL_NMI | CTRL_SPR_1000 ; sprites from $1000 clock A12 once per line
LOG_LATCH    = 31
LOG_SIZE     = 4
HANDLER_COUNT = 5

.segment "BSS"
; IRQs in 8 frames with N = 7 (big-endian): A12, then HSYNC
irq_split:      .res 4          ; BG and sprites in different pattern tables
irq_table:      .res 4          ; in the same table
irq_off:        .res 4          ; rendering off
irq_once:       .res 1          ; IRQs in 2 frames with a handler that disables them
irq_lines:      .res LOG_SIZE * HANDLER_COUNT
irq_log:        .res LOG_SIZE
irq_case:       .res 1
irq_ctrl:       .res 1          ; PPUCTRL during a run
irq_save_a:     .res 1
irq_save_y:     .res 1
phase_slow:     .res 4          ; sled position of the IRQ with VT_CPU_EXT2421 set
phase_fast:     .res 4          ; and clear
irq_start:      .res 1

.segment "TEST_CODE"

.proc probe_irq
    jsr clear_oam_buf
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA

    jsr show_screen
    lda #CTRL_IRQ
    ldx #(irq_split - irq_split)
    jsr count_both
    lda #CTRL_NMI
    ldx #(irq_table - irq_split)
    jsr count_both
    jsr hide_screen
    lda #CTRL_IRQ
    ldx #(irq_off - irq_split)
    jsr count_both
    jsr show_screen

    ; The next checks use A12 clocking, as the stock games do.
    lda #<handle_once
    ldx #>handle_once
    jsr run_two_frames
    sta irq_once
    jsr probe_rearm
    jsr probe_phase
    jsr hide_screen
    lda #<irq_ignore
    sta irq_vec
    lda #>irq_ignore
    sta irq_vec+1
    CHECKS_STATUS irq_checks, 7
    rts
.endproc

; Count IRQs in 8 frames with PPUCTRL = A, clocked by A12 and then by HSYNC, into
; irq_split + X.
.proc count_both
    sta irq_ctrl
    jsr count_irqs
    lda #(VT_PRG_64K | VT_PRG_IRQ_HSYNC)
    sta VT_PRG_CTRL
    inx
    inx
    jsr count_irqs
    lda #VT_PRG_64K
    sta VT_PRG_CTRL
    lda #CTRL_IRQ
    sta irq_ctrl
    rts
.endproc

; Count IRQs in 8 frames with N = 7 into irq_split + X. Keeps X.
.proc count_irqs
    txa
    pha
    lda #<handle_line
    sta irq_vec
    lda #>handle_line
    sta irq_vec+1
    lda #7
    ldx #8
    jsr run_irqs
    pla
    tax
    lda cnt_hi
    sta irq_split+0,x
    lda cnt_lo
    sta irq_split+1,x
    rts
.endproc

.proc show_screen
    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    lda #(MASK_BG | MASK_SPR)
    sta PPUMASK
    rts
.endproc

.proc hide_screen
    jsr wait_vblank
    lda #0
    sta PPUMASK
    rts
.endproc

; Count the IRQs of handler A (low), X (high) over 2 frames; return the count in A.
.proc run_two_frames
    sta irq_vec
    stx irq_vec+1
    lda #63
    ldx #2
    jsr run_irqs
    lda cnt_lo
    rts
.endproc

; Run scanline IRQs with latch A for X frames from vblank on. The NMI ends the run
; even if no IRQ comes.
.proc run_irqs
    sta VT_IRQ_LATCH
    sta VT_IRQ_DISABLE
    lda #0
    sta cnt_lo
    sta cnt_hi
    jsr wait_nmi
    sta VT_IRQ_RELOAD
    sta VT_IRQ_ENABLE
    cli
@frame:
    lda nmi_tick
@wait:
    cmp nmi_tick
    beq @wait
    dex
    bne @frame
    sei
    sta VT_IRQ_DISABLE
    lda #0
    sta PPUCTRL
    rts
.endproc

; Turn on the NMI and wait for the next one.
.proc wait_nmi
    bit PPUSTATUS
    lda irq_ctrl
    sta PPUCTRL
    lda nmi_tick
@wait:
    cmp nmi_tick
    beq @wait
    rts
.endproc

; --- IRQ handlers. Any value acknowledges, reloads or enables. ---
.proc handle_line
    sta VT_IRQ_DISABLE
    sta VT_IRQ_ENABLE
    inc cnt_lo
    bne @done
    inc cnt_hi
@done:
    rti
.endproc

.proc handle_once
    sta VT_IRQ_DISABLE
    inc cnt_lo
    rti
.endproc

; Handlers that log their scanline and re-arm the counter in different ways
rearm_enable:
    jsr log_line
    sta VT_IRQ_DISABLE
    jmp rearm_done

rearm_reload:
    jsr log_line
    sta VT_IRQ_DISABLE
    sta VT_IRQ_RELOAD
    jmp rearm_done

rearm_latch:
    jsr log_line
    sta VT_IRQ_DISABLE
    sta VT_IRQ_LATCH
    jmp rearm_done

rearm_both:
    jsr log_line
    sta VT_IRQ_DISABLE
    sta VT_IRQ_LATCH
    sta VT_IRQ_RELOAD
    jmp rearm_done

rearm_early:
    jsr log_line
    sta VT_IRQ_LATCH
    sta VT_IRQ_RELOAD
    sta VT_IRQ_DISABLE
    ; fall through

rearm_done:
    sta VT_IRQ_ENABLE
    lda irq_save_a
    ldy irq_save_y
    rti

; Store VT_PPU_SYNC of the first LOG_SIZE IRQs. Returns A = LOG_LATCH.
.proc log_line
    sta irq_save_a
    sty irq_save_y
    lda VT_PPU_SYNC
    ldy cnt_lo
    cpy #LOG_SIZE
    bcs @full
    sta irq_log,y
    inc cnt_lo
@full:
    lda #LOG_LATCH
    rts
.endproc

; Fill irq_lines with the log of every handler in rearm_handlers.
.proc probe_rearm
    ldx #0
@handler:
    stx irq_case
    txa
    asl a
    tay
    lda rearm_handlers,y
    sta irq_vec
    lda rearm_handlers+1,y
    sta irq_vec+1
    lda #0
    ldy #(LOG_SIZE - 1)
@clear:
    sta irq_log,y
    dey
    bpl @clear
    lda #LOG_LATCH
    ldx #1
    jsr run_irqs
    lda irq_case
    asl a
    asl a
    tax
    ldy #0
@copy:
    lda irq_log,y
    sta irq_lines,x
    inx
    iny
    cpy #LOG_SIZE
    bne @copy
    ldx irq_case
    inx
    cpx #HANDLER_COUNT
    bne @handler
    rts
.endproc

; --- IRQ delay of VT_CPU_EXT2421 ---
; The return address of an IRQ that interrupts a NOP sled gives its time in steps of
; one NOP (2 cycles). Synchronization to the NMI adds a few steps of jitter.
.proc probe_phase
    ldx #0
    lda #$EA                    ; NOP
@fill:
    sta SLED,x
    inx
    cpx #253
    bne @fill
    lda #$4C                    ; JMP
    sta SLED+253
    lda #<sled_check
    sta SLED+254
    lda #>sled_check
    sta SLED+255
    lda #<handle_phase
    sta irq_vec
    lda #>handle_phase
    sta irq_vec+1
    ldx #3
@sample:
    lda #VT_CPU_NES
    jsr sample_phase
    sta phase_slow,x
    lda #(VT_CPU_NES & ~VT_CPU_EXT2421 & $FF)
    jsr sample_phase
    sta phase_fast,x
    dex
    bpl @sample
    rts
.endproc

; Run the sled with VT_CPU_CTRL = A until an IRQ or the next NMI. Returns A = low
; byte of the interrupted address, or 0 if there was none in the sled. Keeps X.
.proc sample_phase
    sta VT_CPU_CTRL
    lda #0
    sta cnt_lo
    lda #7
    sta VT_IRQ_LATCH
    jsr wait_nmi
    lda nmi_tick
    sta irq_start
    sta VT_IRQ_RELOAD
    sta VT_IRQ_ENABLE
    cli
    jmp SLED
.endproc

; End of one sled pass: give up after the next NMI.
sled_check:
    lda nmi_tick
    cmp irq_start
    bne phase_exit
    jmp SLED

phase_exit:
    sei
    sta VT_IRQ_DISABLE
    lda #0
    sta PPUCTRL
    lda #VT_CPU_NES
    sta VT_CPU_CTRL
    lda cnt_lo
    rts

; Save the interrupted address and return to phase_exit instead.
.proc handle_phase
    sta VT_IRQ_DISABLE
    pla                         ; flags
    tay
    pla
    sta cnt_lo
    pla
    cmp #>SLED
    beq @inside
    lda #0
    sta cnt_lo
@inside:
    lda #>phase_exit
    pha
    lda #<phase_exit
    pha
    tya
    pha
    rti
.endproc

.proc run_test_irq
@rerun:
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 12, 8, str_irq_wait
    jsr probe_irq
    jsr ppu_off
    DRAW_CHECKS str_irq_title, irq_checks
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.segment "TEST_RODATA"
str_irq_wait:  .asciiz "MEASURING..."
str_irq_title: .asciiz "TEST 14: SCANLINE IRQ"
rearm_handlers: .word rearm_enable, rearm_reload, rearm_latch, rearm_both, rearm_early
irq_checks:
    NOTE  "IRQS IN 8 FRAMES, N=7:"
    SHOW  " A12/HSYNC", irq_split, 4
    SHOW  " 1 TABLE A12/HS", irq_table, 4
    CHECK " OFF A12/HSYNC", irq_off, {0, 0, 0, 0}
    CHECK "ONE, DISABLED", irq_once, {1}
    NOTE  "LINES OF 4 IRQS, N=31, AFTER"
    NOTE  "$4103, THESE WRITES, $4104:"
    CHECK " NONE", irq_lines+0, {$20, $21, $22, $23}
    CHECK " $4102", irq_lines+4, {$20, $21, $22, $23}
    CHECK " $4101", irq_lines+8, {$20, $40, $60, $80}
    CHECK " $4101, $4102", irq_lines+12, {$20, $40, $60, $80}
    CHECK " BOTH, 4103 END", irq_lines+16, {$20, $40, $60, $80}
    NOTE  "IRQ TIME IN 2-CYCLE STEPS:"
    SHOW  " $411C=$21", phase_slow, 4
    SHOW  " $411C=$01", phase_fast, 4
    .byte CHECKS_END
