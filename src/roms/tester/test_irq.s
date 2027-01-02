; Test 14: scanline IRQ ($4101-$4104), clocked by PPU A12 or by HSYNC ($410B b7).
; Counting IRQs with latch N over N + 1 frames gives the counter clocks per frame,
; if an IRQ comes every N + 1 clocks. Two values of N must then agree.
; The handler must reload the counter: without it, every later clock is an IRQ (R27).

.include "tester.inc"

SLED         = DMA_BUF          ; 253 NOPs and a jump, in RAM
SPLIT_GAP    = 20               ; latch of the second split
CTRL_IRQ     = CTRL_NMI | CTRL_SPR_1000 ; sprites from $1000 clock A12 once per line

.segment "BSS"
irq_a12:        .res 4          ; clocks per frame with N = 7 and N = 15 (big-endian)
irq_hsync:      .res 4
irq_off:        .res 4          ; rendering off, N = 7: A12, then HSYNC
irq_table:      .res 4          ; BG and sprites in one pattern table, N = 7: as above
irq_lines:      .res 2          ; IRQs in 8 frames, N = 7, if the handler does not reload
irq_ctrl:       .res 1          ; PPUCTRL during a run
irq_rule:       .res 2          ; 1 if both values of N agree: A12, HSYNC
irq_once:       .res 1          ; IRQs in 2 frames with a handler that disables them
irq_twice:      .res 1          ; and with a handler that starts one more
irq_sync:       .res 2          ; VT_PPU_SYNC in the handler for N = 31 and N = 63
phase_slow:     .res 4          ; sled position of the IRQ with VT_CPU_EXT2421 set
phase_fast:     .res 4          ; and clear
irq_start:      .res 1

.segment "TEST_CODE"

.proc probe_irq
    jsr clear_oam_buf
    lda #CTRL_IRQ
    sta irq_ctrl
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA

    jsr show_screen
    ldx #0
    jsr count_pair
    lda #(VT_PRG_64K | VT_PRG_IRQ_HSYNC)
    sta VT_PRG_CTRL
    ldx #4
    jsr count_pair
    lda #CTRL_NMI
    sta irq_ctrl
    ldx #14                     ; irq_table + 2
    jsr count_short
    lda #VT_PRG_64K
    sta VT_PRG_CTRL
    ldx #12                     ; irq_table
    jsr count_short
    lda #CTRL_IRQ
    sta irq_ctrl
    lda #(VT_PRG_64K | VT_PRG_IRQ_HSYNC)
    sta VT_PRG_CTRL
    jsr hide_screen
    ldx #10                     ; irq_off + 2
    jsr count_short
    lda #VT_PRG_64K
    sta VT_PRG_CTRL
    ldx #8                      ; irq_off
    jsr count_short
    jsr show_screen

    ldx #0
    jsr compare_pair
    sta irq_rule+0
    ldx #4
    jsr compare_pair
    sta irq_rule+1

    ; The next checks use A12 clocking, as the stock games do.
    lda #<handle_line
    sta irq_vec
    lda #>handle_line
    sta irq_vec+1
    lda #7
    ldx #8
    jsr run_irqs
    lda cnt_hi
    sta irq_lines+0
    lda cnt_lo
    sta irq_lines+1

    lda #<handle_once
    ldx #>handle_once
    jsr run_two_frames
    sta irq_once
    lda #<handle_twice
    ldx #>handle_twice
    jsr run_two_frames
    sta irq_twice

    lda #<handle_sync
    sta irq_vec
    lda #>handle_sync
    sta irq_vec+1
    lda #31
    ldx #1
    jsr run_irqs
    lda cnt_lo
    sta irq_sync+0
    lda #63
    ldx #1
    jsr run_irqs
    lda cnt_lo
    sta irq_sync+1

    jsr probe_phase
    jsr hide_screen
    lda #<irq_ignore
    sta irq_vec
    lda #>irq_ignore
    sta irq_vec+1
    CHECKS_STATUS irq_checks, 7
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

; Measure clocks per frame with N = 7 and N = 15 into irq_a12 + X.
.proc count_pair
    jsr count_short
    inx
    inx
    lda #15
    bne count_clocks
.endproc

.proc count_short
    lda #7
    ; fall through
.endproc

; Measure clocks per frame with N = A into irq_a12 + X. Keeps X.
.proc count_clocks
    tay
    txa
    pha
    lda #<handle_count
    sta irq_vec
    lda #>handle_count
    sta irq_vec+1
    tya
    tax
    inx
    jsr run_irqs
    pla
    tax
    lda cnt_hi
    sta irq_a12+0,x
    lda cnt_lo
    sta irq_a12+1,x
    rts
.endproc

; Return A = 1 if the two words at irq_a12 + X differ by at most 1 and are not 0.
.proc compare_pair
    lda irq_a12+0,x
    ora irq_a12+1,x
    beq @no
    sec
    lda irq_a12+1,x
    sbc irq_a12+3,x
    tay
    lda irq_a12+0,x
    sbc irq_a12+2,x
    beq @above
    cmp #$FF
    bne @no
    cpy #$FF
    beq @yes
@no:
    lda #0
    rts
@above:
    cpy #2
    bcs @no
@yes:
    lda #1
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

; --- IRQ handlers ---
handle_count:
    sta VT_IRQ_RELOAD
handle_line:
    sta VT_IRQ_DISABLE          ; acknowledge; any value
    sta VT_IRQ_ENABLE
    inc cnt_lo
    bne @done
    inc cnt_hi
@done:
    rti

.proc handle_once
    sta VT_IRQ_DISABLE
    inc cnt_lo
    rti
.endproc

.proc handle_twice
    pha
    sta VT_IRQ_DISABLE
    inc cnt_lo
    lda cnt_lo
    cmp #2
    bcs @done
    lda #SPLIT_GAP
    sta VT_IRQ_LATCH
    sta VT_IRQ_RELOAD
    sta VT_IRQ_ENABLE
@done:
    pla
    rti
.endproc

.proc handle_sync
    pha
    lda VT_PPU_SYNC
    sta cnt_lo
    sta VT_IRQ_DISABLE
    pla
    rti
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
irq_checks:
    NOTE  "CLOCKS PER FRAME (EF = 239):"
    SHOW  " A12 N=7/15", irq_a12, 4
    SHOW  " HSYNC N=7/15", irq_hsync, 4
    SHOW  " OFF A12/HSYNC", irq_off, 4
    SHOW  " 1 TABLE A12/HS", irq_table, 4
    CHECK "EVERY N+1", irq_rule, {1, 1}
    SHOW  "NO RELOAD N=7", irq_lines, 2
    CHECK "ONE, DISABLED", irq_once, {1}
    CHECK "TWO SPLITS", irq_twice, {2}
    SHOW  "$2030 N=31/63", irq_sync, 2
    NOTE  "IRQ TIME IN 2-CYCLE STEPS:"
    SHOW  " $411C=$21", phase_slow, 4
    SHOW  " $411C=$01", phase_fast, 4
    .byte CHECKS_END
