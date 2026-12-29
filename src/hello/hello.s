; Original deterministic checkerboard test. No NMI, IRQ, sprites or music.
.segment "HEADER"
.byte $4E, $45, $53, $1A, 2, 4, $40, $00
.res 8, 0

.segment "CODE"
.proc reset
    sei
    cld
    ldx #$FF
    txs
    lda #$40
    sta $4017
    lda #0
    sta $2000
    sta $2001
    sta $4010
    sta $4015
    sta $E000
    bit $2002
wait1:
    bit $2002
    bpl wait1
wait2:
    bit $2002
    bpl wait2

    ; Configure CHR banks; code and vectors stay in the fixed last PRG bank.
    ldx #0
banks:
    stx $8000
    lda banks_init,x
    sta $8001
    inx
    cpx #8
    bne banks
    lda #1
    sta $A000

    bit $2002
    lda #$3F
    sta $2006
    lda #0
    sta $2006
    ldx #0
load_palette:
    lda palette,x
    sta $2007
    inx
    cpx #32
    bne load_palette

    ; 30 rows * 32 tiles. Flip tile parity at each row.
    bit $2002
    lda #$20
    sta $2006
    lda #0
    sta $2006
    lda #0
    ldy #30
row:
    ldx #32
tile:
    sta $2007
    eor #1
    dex
    bne tile
    eor #1
    dey
    bne row

    ; Clear all 64 attribute bytes.
    lda #0
    ldx #64
attributes:
    sta $2007
    dex
    bne attributes

wait3:
    bit $2002
    bpl wait3
    lda #0
    sta $2005
    sta $2005
    sta $2000
    lda #$0A
    sta $2001
forever:
    jmp forever
.endproc

.proc interrupt
    rti
.endproc

.segment "RODATA"
banks_init:
.byte 0, 2, 4, 5, 6, 7, 0, 1
palette:
.repeat 8
    .byte $0F, $30, $16, $21
.endrepeat

.segment "VECTORS"
.word interrupt, reset, interrupt

.segment "CHR"
; Tile 0 is transparent/background 0. Tile 1 is solid palette index 1.
.res 16, 0
.res 8, $FF
.res 8, 0
.res $8000 - 32, 0

.segment "PRGPAD"
.res $6000, $FF
