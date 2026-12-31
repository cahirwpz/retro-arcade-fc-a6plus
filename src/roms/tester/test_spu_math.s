; Test 9: SPU behavior that the stock SPU ROM relies on (docs/spu-rom.md): summer
; strobes and writes, decoder pages, flash bank crossing, opcode $80 and clocks.
; Controls: A=run again, B=menu.

.include "tester.inc"

; Main-CPU addresses of the spu_math.s results ($4B00-$4B1B)
MATH_RES     = VT_SPU_RAM + $300
MATH_DONE    = MATH_RES + $00
MATH_STAGE   = MATH_RES + $01
MATH_TMO     = MATH_RES + $02
MATH_SUM     = MATH_RES + $04
MATH_WRITE   = MATH_RES + $08
MATH_DEC98   = MATH_RES + $0C
MATH_DEC18   = MATH_RES + $10
MATH_BANK    = MATH_RES + $14
MATH_BRA     = MATH_RES + $17
MATH_LOOPS   = MATH_RES + $18
MATH_IRQS    = MATH_RES + $1A

MATH_DONE_OK = $A5
MATH_FRAMES  = 60               ; frames per timer measurement

.segment "BSS"
math_irqs:      .res 2          ; timer IRQs counted over MATH_FRAMES frames

.segment "CODE"                 ; PRG_HI: PRG_LO is nearly full

.proc run_test_spu_math
@again:
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_math_title
    PRINT_STR 3, 2, str_math_rule
    PRINT_STR 12, 8, str_math_wait
    jsr ppu_on
    jsr boot_spu_math
    jsr measure_spu_timer
    jsr draw_math_page
    jsr wait_b_or_a
    bne @again
    lda #VT_SPU_HOLD_RESET
    sta VT_SPU_CTRL
    rts
.endproc

; Load spu_math.bin at $4900, start the SPU and wait up to 30 frames for it.
.proc boot_spu_math
    lda #VT_SPU_HOLD_RESET
    sta VT_SPU_CTRL
    sta VT_EXT_ROM_BANK
    ldx #0
@copy:
    lda #0
    sta VT_SPU_RAM,x            ; operands
    sta MATH_RES,x
    lda spu_math_bin,x
    sta VT_SPU_RAM + $100,x
    lda spu_math_bin+$100,x
    sta VT_SPU_RAM + $200,x
    inx
    bne @copy

    ldx #5
@vectors:
    lda spu_math_vec,x
    sta VT_SPU_VEC_IRQ,x
    dex
    bpl @vectors

    lda #VT_SPU_RUN
    sta VT_SPU_CTRL
    lda #30
    sta tmp0
@wait:
    lda MATH_DONE
    cmp #MATH_DONE_OK
    beq @done
    jsr wait_vblank
    dec tmp0
    bne @wait
@done:
    rts
.endproc

; Count SPU timer IRQs over MATH_FRAMES frames.
.proc measure_spu_timer
    jsr wait_vblank
    jsr read_math_irqs
    sta math_irqs+0
    stx math_irqs+1
    lda #MATH_FRAMES
    sta tmp0
@frame:
    jsr wait_vblank
    dec tmp0
    bne @frame
    jsr read_math_irqs
    sec
    sbc math_irqs+0
    sta math_irqs+0
    txa
    sbc math_irqs+1
    sta math_irqs+1
    rts
.endproc

; Read the running 16-bit IRQ counter: A = low, X = high.
.proc read_math_irqs
@retry:
    ldx MATH_IRQS+1
    lda MATH_IRQS+0
    cpx MATH_IRQS+1
    bne @retry
    rts
.endproc

.proc draw_math_page
    jsr ppu_off
    PRINT_STR 5, 2, str_math_state
    lda MATH_DONE
    jsr print_hex
    PRINT_STR 5, 12, str_math_stage
    lda MATH_STAGE
    jsr print_hex
    PRINT_STR 5, 22, str_math_tmo
    lda MATH_TMO
    jsr print_hex

    PRINT_HEX4_AT 7, 2, str_math_sum, MATH_SUM
    PRINT_STR 8, 3, str_math_sum_hint
    PRINT_STR 9, 2, str_math_write
    lda MATH_WRITE+0
    ldx MATH_WRITE+1
    jsr print_hex16

    PRINT_HEX4_AT 11, 2, str_math_d98, MATH_DEC98
    PRINT_HEX4_AT 12, 2, str_math_d18, MATH_DEC18
    PRINT_STR 13, 3, str_math_dec_hint

    PRINT_STR 15, 2, str_math_bank
    lda MATH_BANK+0
    jsr print_hex
    lda #' '
    jsr putc
    lda MATH_BANK+1
    ldx MATH_BANK+2
    jsr print_hex16
    PRINT_STR 16, 3, str_math_bank_hint

    PRINT_STR 18, 2, str_math_bra
    lda MATH_BRA
    jsr print_hex
    PRINT_STR 19, 3, str_math_bra_hint

    PRINT_STR 21, 2, str_math_irqs
    lda math_irqs+1
    ldx math_irqs+0
    jsr print_hex16
    PRINT_STR 22, 3, str_math_irqs_hint
    PRINT_STR 23, 2, str_math_loops
    lda MATH_LOOPS+1
    ldx MATH_LOOPS+0
    jsr print_hex16
    PRINT_STR 24, 3, str_math_loops_hint

    PRINT_STR 26, 2, str_math_keys
    jmp ppu_on
.endproc

.segment "RODATA"
spu_math_bin:
    .incbin "spu_math.bin"
.assert * - spu_math_bin = $200, error, "spu_math.bin must fill two pages"

spu_math_vec:   .word $1903, $1906, $1900 ; IRQ, NMI, RESET entry points

str_math_title:      .asciiz "TEST 9: SPU MATH & CLOCK"
str_math_rule:       .asciiz "----------------------------"
str_math_wait:       .asciiz "MEASURING..."
str_math_state:      .asciiz "DONE:"
str_math_stage:      .asciiz "STAGE:"
str_math_tmo:        .asciiz "TMO:"
str_math_sum:        .asciiz "SUM 0/2/4/WAIT: "
str_math_sum_hint:   .asciiz "(STROBES; CONSOLE 00030F00)"
str_math_write:      .asciiz "SUM WRITE 1234: "
str_math_d98:        .asciiz "DECODE $98    : "
str_math_d18:        .asciiz "DECODE $18    : "
str_math_dec_hint:   .asciiz "(HI LO LAST POS)"
str_math_bank:       .asciiz "BANK X, 0 1   : "
str_math_bank_hint:  .asciiz "(X=0:WRAP X=1:CARRY)"
str_math_bra:        .asciiz "OPCODE $80    : "
str_math_bra_hint:   .asciiz "(BA=BRA EA=NOP)"
str_math_irqs:       .asciiz "IRQ/60 FRAMES : "
str_math_irqs_hint:  .asciiz "(0A39=10.7MHZ 1472=21.5MHZ)"
str_math_loops:      .asciiz "LOOPS/IRQ     : "
str_math_loops_hint: .asciiz "(01F8=8-CYCLE LOOP 023F=7)"
str_math_keys:       .asciiz "A:RUN AGAIN  B:MENU"
