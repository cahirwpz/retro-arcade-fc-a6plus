; SPU-side program for test 9, linked at SPU $1900 (main CPU $4900).
; Fixed entry jump table at $1900: RESET=$1900, IRQ=$1903, NMI=$1906.
; Page $18 holds the operands, as in the stock SPU ROM (docs/spu-rom.md).

.include "spu_hw.inc"

SLOT      = $1800               ; 8B: decoder slot
WORDS     = $1840               ; 4 words to add: 1, 2, 4, 8
ZEROS     = $1850               ; 4 zero words (page cleared by the main CPU)

; Results ($1B00-$1B1B <-> main CPU $4B00-$4B1B)
R_DONE    = $1B00               ; 1B: $A5 after all one-shot checks
R_STAGE   = $1B01               ; 1B: last check started (1-5)
R_TMO     = $1B02               ; 1B: decoder polls that timed out
R_SUM     = $1B04               ; 4B: sum low byte after 0, 2, 4 strobes, plain wait
R_WRITE   = $1B08               ; 2B: $2210/$2211 after writing $12/$34
R_DEC98   = $1B0C               ; 4B: result high, low, last output, position
R_DEC18   = $1B10               ; 4B: same through page $18
R_BANK    = $1B14               ; 3B: read across the bank end, $00:$0011, $01:$0011
R_BRA     = $1B17               ; 1B: $BA if $80 branched, $EA if it fell through
R_LOOPS   = $1B18               ; 2B: idle loops between the last two timer IRQs
R_IRQS    = $1B1A               ; 2B: timer IRQ counter

.segment "ZEROPAGE"
loops:    .res 2

.segment "CODE"

    jmp math_reset              ; $1900
    jmp math_irq                ; $1903
    rti                         ; $1906

math_reset:
    sei
    cld
    ldx #$FF
    txs

    ; 1. Count strobes. The stock ROM writes $2288 and then $22B6 once in stereo
    ; mode and three times in mono mode before it reads the sum.
    inc R_STAGE
    lda #0
    sta SPU_ADD_CFG0
    sta SPU_ADD_CFG1
    lda #>WORDS
    sta SPU_ADD_ADDR_HI
    ldx #6
@words:
    lda word_tbl,x
    sta WORDS,x
    dex
    dex
    bpl @words

    jsr sum_zero
    sta SPU_ADD_ADDR_LO
    ldx SPU_ADD_RES_LO
    stx R_SUM+0

    jsr sum_zero
    sta SPU_ADD_ADDR_LO
    sta SPU_ADD_TRIG0
    sta SPU_ADD_TRIG1
    ldx SPU_ADD_RES_LO
    stx R_SUM+1

    jsr sum_zero
    sta SPU_ADD_ADDR_LO
    sta SPU_ADD_TRIG0
    sta SPU_ADD_TRIG1
    sta SPU_ADD_TRIG1
    sta SPU_ADD_TRIG1
    ldx SPU_ADD_RES_LO
    stx R_SUM+2

    jsr sum_zero
    sta SPU_ADD_ADDR_LO
    jsr delay                   ; time only, no strobes
    ldx SPU_ADD_RES_LO
    stx R_SUM+3

    ; 2. Write the sum register. It holds $000F if writes are ignored.
    inc R_STAGE
    lda #$12
    sta SPU_ADD_RES_HI
    lda #$34
    sta SPU_ADD_RES_LO
    lda SPU_ADD_RES_HI
    sta R_WRITE+0
    lda SPU_ADD_RES_LO
    sta R_WRITE+1

    ; 3. Decode one nibble of the same slot through both pages.
    inc R_STAGE
    lda #$98
    ldy #0
    jsr decode
    lda #$18
    ldy #(R_DEC18 - R_DEC98)
    jsr decode

    ; 4. Read flash across the end of bank $00: $FFFF + $12 = $1:0011.
    inc R_STAGE
    lda #$00
    spu_setdbk
    ldx #$12
    spu_ldabank_abx $FFFF
    sta R_BANK+0
    ldx #0
    spu_ldabank_abx $0011
    sta R_BANK+1
    lda #$01
    spu_setdbk
    spu_ldabank_abx $0011
    sta R_BANK+2

    ; 5. Opcode $80.
    inc R_STAGE
    lda #$BA
    spu_bra @taken
    lda #$EA
@taken:
    sta R_BRA

    lda #$A5
    sta R_DONE

    ; Run the sample timer with a reload of -4096 and count idle loops.
    lda #0
    sta loops+0
    sta loops+1
    sta SPU_TMR_LO
    lda #$F0
    sta SPU_TMR_HI
    lda #(SPU_TMR_EN | SPU_TMR_IRQ_EN)
    sta SPU_TMR_CTRL
    cli
@idle:
    inc loops+0                 ; 8 cycles per loop on a 6502; 7 on the console
    bne @idle
    inc loops+1
    jmp @idle

math_irq:
    pha
    sta SPU_TMR_ACK
    inc R_IRQS+0
    bne @loops
    inc R_IRQS+1
@loops:
    lda loops+0
    sta R_LOOPS+0
    lda loops+1
    sta R_LOOPS+1
    lda #0
    sta loops+0
    sta loops+1
    pla
    rti

; Set the sum to zero, so a stale result reads as 0. Returns A = <WORDS.
sum_zero:
    lda #<ZEROS
    sta SPU_ADD_ADDR_LO
    sta SPU_ADD_TRIG0
    sta SPU_ADD_TRIG1
    sta SPU_ADD_TRIG1
    sta SPU_ADD_TRIG1
    jsr delay
    lda #<WORDS
    rts

; Wait 160 cycles; keeps A.
delay:
    ldy #32
@loop:
    dey
    bne @loop
    rts

; Fill the slot, decode through page A and store 4 bytes at R_DEC98 + Y.
decode:
    pha
    ldx #7
@slot:
    lda slot_tbl,x
    sta SLOT,x
    dex
    bpl @slot
    pla
    sta SPU_ADPCM_ADDR_HI
    lda #<SLOT
    sta SPU_ADPCM_ADDR_LO
    ldx #0
@poll:
    lda SPU_ADPCM_STAT
    beq @ready
    dex
    bne @poll
    inc R_TMO
@ready:
    lda SPU_ADPCM_RES_HI
    sta R_DEC98+0,y
    lda SPU_ADPCM_RES_LO
    sta R_DEC98+1,y
    lda SLOT+SPU_ADPCM_ST_LAST
    sta R_DEC98+2,y
    lda SLOT+SPU_ADPCM_ST_POS
    sta R_DEC98+3,y
    rts

word_tbl: .word 1, 2, 4, 8      ; high bytes stay zero from the page clear
; Filter 1, step 0, nibble 1, volume $40. R14 gives 14 * $40 = $0380.
slot_tbl: .byte $10, $21, $40, 0, 0, 0, 0, 0
