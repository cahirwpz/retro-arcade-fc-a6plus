; Original deterministic checkerboard test. No NMI, IRQ, sprites or music.

.include "ppu.inc"
.include "apu.inc"
.include "mmc3.inc"

.segment "HEADER"
.byte $4E, $45, $53, $1A, 2, 4, $40, $00
.res 8, 0

.segment "CODE"
.proc reset
    sei
    cld
    ldx #$FF
    txs
    lda #FRAME_IRQ_OFF
    sta JOY2_FRAME
    lda #0
    sta PPUCTRL
    sta PPUMASK
    sta APU_DMC_FREQ
    sta APU_STATUS
    sta MMC3_IRQ_DIS
    bit PPUSTATUS
wait1:
    bit PPUSTATUS
    bpl wait1
wait2:
    bit PPUSTATUS
    bpl wait2

    ; Configure CHR banks; code and vectors stay in the fixed last PRG bank.
    ldx #0
banks:
    stx MMC3_BANK_SEL
    lda banks_init,x
    sta MMC3_BANK_DATA
    inx
    cpx #8
    bne banks
    lda #MMC3_MIRROR_H
    sta MMC3_MIRROR

    bit PPUSTATUS
    lda #$3F
    sta PPUADDR
    lda #0
    sta PPUADDR
    ldx #0
load_palette:
    lda palette,x
    sta PPUDATA
    inx
    cpx #32
    bne load_palette

    ; 30 rows * 32 tiles. Flip tile parity at each row.
    bit PPUSTATUS
    lda #$20
    sta PPUADDR
    lda #0
    sta PPUADDR
    lda #0
    ldy #30
row:
    ldx #32
tile:
    sta PPUDATA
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
    sta PPUDATA
    dex
    bne attributes

wait3:
    bit PPUSTATUS
    bpl wait3
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #MASK_BG
    sta PPUMASK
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
