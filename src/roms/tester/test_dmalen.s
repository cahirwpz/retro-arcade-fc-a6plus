; Test 12: VRAM DMA lengths, unaligned sources, page crossing, +32 steps and
; consecutive pages. Every case writes to PPU $2800 over a guard value.

.include "tester.inc"

; 2 source pages: byte = address low byte, inverted in the second page
DMA_SRC      = VT_WRAM
DMA_READ     = VT_WRAM + $200   ; 512 bytes read back from PPU $2800
GUARD        = $EE

CASE_COUNT   = 11
CASE_CROSS32 = 8                ; the cases whose next byte the page shows
CASE_ODD16   = 9
CASE_ODD32   = 10

.segment "BSS"
; Per case: bytes written, then bytes that match a linear source (big-endian words)
len_res:        .res 4 * CASE_COUNT
len_next:       .res 3          ; first byte after the matching ones
len_step:       .res 2          ; matches at +32 steps, and the guard beside them
len_pages:      .res 4          ; as len_res, for two pages in a row
len_case:       .res 1

.segment "TEST_CODE"

; Set the PPU address to A (high), X (low).
.proc set_ppu_addr
    bit PPUSTATUS
    sta PPUADDR
    stx PPUADDR
    rts
.endproc

; Start a DMA: A = VT_DMA_CTRL value, X = source low, Y = source high.
; VT_DMA_CTRL reloads bits 7-4 of VT_DMA_SRC_LO, so the order matters.
.proc start_dma
    sta VT_DMA_CTRL
    stx VT_DMA_SRC_LO
    sty OAMDMA
    rts
.endproc

.proc stop_dma
    lda #0
    sta VT_DMA_CTRL
    sta VT_DMA_SRC_LO
    sta VT_DMA_EXT
    rts
.endproc

.proc probe_dmalen
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    ldx #0
@fill:
    txa
    sta DMA_SRC,x
    eor #$FF
    sta DMA_SRC+$100,x
    inx
    bne @fill

    lda #0
    sta len_case
@case:
    jsr prepare_target
    ldy len_case
    ldx case_src,y
    lda case_ctrl,y
    ldy #>DMA_SRC
    jsr start_dma
    jsr stop_dma
    ldx len_case
    lda case_src,x
    jsr measure
    lda len_case
    asl a
    asl a
    tax
    ldy #0
@store:
    lda len_pages,y             ; measure leaves its result here
    sta len_res,x
    inx
    iny
    cpy #4
    bne @store
    inc len_case
    lda len_case
    cmp #CASE_COUNT
    bne @case

    ; The first wrong byte of an unaligned case tells where the DMA went on reading.
    ldx #2
@next:
    lda next_case,x
    asl a
    asl a
    tay
    lda len_res+3,y             ; bytes that matched
    tay
    txa
    pha
    lda next_case,x
    jsr reread_case
    pla
    tax
    lda tmp0
    sta len_next,x
    dex
    bpl @next

    ; 32 bytes at +32 steps: one column of the nametable
    jsr prepare_target
    lda #CTRL_INC_32
    sta PPUCTRL
    lda #(VT_DMA_VRAM | VT_DMA_LEN_32)
    ldx #$40
    ldy #>DMA_SRC
    jsr start_dma
    jsr stop_dma
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    stx len_step
    lda PPUDATA                 ; buffered read
@column:
    lda PPUDATA
    cmp DMA_SRC+$40,x
    bne @differs
    inc len_step
@differs:
    inx
    cpx #32
    bne @column
    lda #0
    sta PPUCTRL
    lda #$28
    ldx #$01
    jsr set_ppu_addr
    lda PPUDATA
    lda PPUDATA
    sta len_step+1

    ; Two pages: the second write to OAMDMA only gives the next source page.
    jsr prepare_target
    lda #(VT_DMA_VRAM | VT_DMA_LEN_256)
    ldx #$00
    ldy #>DMA_SRC
    jsr start_dma
    lda #>(DMA_SRC + $100)
    sta OAMDMA
    jsr stop_dma
    lda #$00
    jsr measure

    lda #0
    jsr fill_nt28
    CHECKS_STATUS dmalen_checks, 5
    rts
.endproc

; Run case A again and return the byte at index Y of the target in tmp0.
.proc reread_case
    sta len_case
    tya
    pha
    jsr prepare_target
    ldy len_case
    ldx case_src,y
    lda case_ctrl,y
    ldy #>DMA_SRC
    jsr start_dma
    jsr stop_dma
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    pla
    sta PPUADDR
    lda PPUDATA                 ; buffered read
    lda PPUDATA
    sta tmp0
    rts
.endproc

; Fill PPU $2800-$2BFF with the guard, and aim a VRAM DMA at $2800.
.proc prepare_target
    lda #GUARD
    jsr fill_nt28
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    rts
.endproc

.proc fill_nt28
    pha
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    pla
    ldy #4
@loop:
    sta PPUDATA
    inx
    bne @loop
    dey
    bne @loop
    rts
.endproc

; Read 512 bytes from PPU $2800 and compare them with DMA_SRC + A onwards.
; Sets len_pages to the written and the matching length.
.proc measure
    sta cur_lo
    lda #>DMA_SRC
    sta cur_hi
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    lda PPUDATA                 ; buffered read
@read0:
    lda PPUDATA
    sta DMA_READ,x
    inx
    bne @read0
@read1:
    lda PPUDATA
    sta DMA_READ+$100,x
    inx
    bne @read1

    stx ptr_lo
    stx len_pages+0
    stx len_pages+1
    lda #>DMA_READ
    sta ptr_hi
    ldy #0                      ; X = page
@written:
    lda (ptr_lo),y
    cmp #GUARD
    beq @guard
    tya
    clc
    adc #1
    sta len_pages+1
    txa
    adc #0
    sta len_pages+0
@guard:
    iny
    bne @written
    inc ptr_hi
    inx
    cpx #2
    bne @written

    lda #>DMA_READ
    sta ptr_hi
    ldx #0
@match:
    lda (ptr_lo),y
    cmp (cur_lo),y
    bne @end
    iny
    bne @match
    inc ptr_hi
    inc cur_hi
    inx
    cpx #2
    bne @match
@end:
    stx len_pages+2
    sty len_pages+3
    rts
.endproc

.proc run_test_dmalen
@rerun:
    jsr ppu_off
    jsr probe_dmalen
    DRAW_CHECKS str_dmalen_title, dmalen_checks
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.segment "TEST_RODATA"
case_ctrl:
    .byte VT_DMA_VRAM | VT_DMA_LEN_2, VT_DMA_VRAM | VT_DMA_LEN_4
    .byte VT_DMA_VRAM | VT_DMA_LEN_8, VT_DMA_VRAM | VT_DMA_LEN_16
    .byte VT_DMA_VRAM | VT_DMA_LEN_32, VT_DMA_VRAM | VT_DMA_LEN_64
    .byte VT_DMA_VRAM | VT_DMA_LEN_128, VT_DMA_VRAM | VT_DMA_LEN_256
    .byte VT_DMA_VRAM | VT_DMA_LEN_32, VT_DMA_VRAM | VT_DMA_LEN_16
    .byte VT_DMA_VRAM | VT_DMA_LEN_32
case_src:       .byte $80, $80, $80, $80, $80, $80, $80, $10, $F0, $88, $85
next_case:      .byte CASE_CROSS32, CASE_ODD16, CASE_ODD32

str_dmalen_title: .asciiz "TEST 12: DMA LENGTHS"
dmalen_checks:
    NOTE  "BYTES WRITTEN, THEN IN ORDER"
    CHECK "2 FROM $80", len_res+0, {1, 0, 1, 0} ; the A6Plus copies 256 (R27)
    CHECK "4 FROM $80", len_res+4, {1, 0, 1, 0}
    CHECK "8 FROM $80", len_res+8, {1, 0, 1, 0}
    CHECK "16 FROM $80", len_res+12, {0, 16, 0, 16}
    CHECK "32 FROM $80", len_res+16, {0, 32, 0, 32}
    CHECK "64 FROM $80", len_res+20, {0, 64, 0, 64}
    CHECK "128 FROM $80", len_res+24, {0, 128, 0, 128}
    CHECK "256 FROM $10", len_res+28, {1, 0, 1, 0}
    CHECK "32 FROM $F0", len_res+32, {0, 32, 0, 32}
    CHECK "16 FROM $88", len_res+36, {0, 16, 0, 16}
    CHECK "32 FROM $85", len_res+40, {0, 32, 0, 32}
    SHOW  " THEN CAME", len_next, 3
    CHECK "32 AT +32 STEPS", len_step, {32, GUARD}
    CHECK "2 PAGES", len_pages, {2, 0, 2, 0}
    .byte CHECKS_END
