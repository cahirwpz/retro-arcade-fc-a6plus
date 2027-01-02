; Test 13: DMA into RGB555 colors, and the two bits of VT_DMA_EXT. Bit 1 uses
; VT_DMA_SRC_LO. With bit 0 set, nothing answers at VT_WRAM: the DMA copies what was
; last on the bus, here the return address of the JSR to start_dma (R27).
; Palette and OAM targets need a picture: PPU $3F00 and OAMDATA do not read back (R27).

.include "tester.inc"

LINEAR_SRC   = VT_WRAM          ; byte = address low byte; DMA_BUF holds the same
SRC_LO       = $40
GUARD        = $EE
DMA_COUNT    = 16
TOO_MANY     = $80              ; flag: the byte after DMA_COUNT changed as well
ROM_PAGE     = $C0              ; this test's code: unlike bytes, no pattern

.segment "BSS"
cg_match:       .res 1          ; colors bytes that arrived, of 32
; Bytes that arrived with VT_DMA_EXT = 0-3
ext_wram:       .res 4          ; from VT_WRAM
ext_ram:        .res 4          ; from VT_RAM
ext_rom:        .res 4          ; from PRG ROM
ext_got:        .res 4          ; first bytes at the target with VT_DMA_EXT = 3
ext_page:       .res 1          ; source page
ext_read:       .res DMA_COUNT + 1

.segment "TEST_CODE"

.proc probe_dmadst
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    ldx #0
@fill:
    txa
    sta LINEAR_SRC,x
    sta DMA_BUF,x
    inx
    bne @fill

    jsr probe_colors
    jsr load_std_palette        ; the colors overlap it in R14

    lda #ROM_PAGE
    ldy #(ext_rom - ext_wram)
    jsr count_ext
    lda #>DMA_BUF
    ldy #(ext_ram - ext_wram)
    jsr count_ext
    lda #>LINEAR_SRC
    ldy #0
    jsr count_ext

    ldx #3
    jsr ext_transfer            ; keeps X
@got:
    lda ext_read,x
    sta ext_got,x
    dex
    bpl @got
    CHECKS_STATUS dmadst_checks, 6
    rts
.endproc

; DMA 32 bytes to PPU $3C00 in extended mode and count them in VT_WIN_CGRAM.
.proc probe_colors
    lda #VT_PPU_COLCOMP
    sta VT_PPU_MODE1
    lda #(VT_VID2_EXT | VT_VID2_BIT1)
    sta VT_EXT_VID2
    ldx #31
    lda #0
@clear:
    sta VT_WIN_CGRAM_BG,x
    dex
    bpl @clear
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    lda #>PPU_CGRAM
    ldx #<PPU_CGRAM
    stx cg_match
    jsr set_ppu_addr
    lda #(VT_DMA_VRAM | VT_DMA_LEN_32)
    ldx #$40
    ldy #>LINEAR_SRC
    jsr start_dma
    jsr stop_dma
    ldx #31
@count:
    lda VT_WIN_CGRAM_BG,x
    cmp LINEAR_SRC+$40,x
    bne @next
    inc cg_match
@next:
    dex
    bpl @count
    lda #0
    sta VT_EXT_VID2
    sta VT_PPU_MODE1
    rts
.endproc

; Count the bytes that arrive from page A for VT_DMA_EXT = 0-3, into ext_wram + Y.
.proc count_ext
    sta ext_page
    sty tmp1
    ldx #3
@value:
    jsr ext_transfer
    pha
    txa
    clc
    adc tmp1
    tay
    pla
    sta ext_wram,y
    dex
    bpl @value
    rts
.endproc

; VRAM DMA with VT_DMA_EXT = X. Leaves the target in ext_read and returns the number
; of bytes that arrived in A. Keeps X.
.proc ext_transfer
    txa
    pha
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    lda #GUARD
    ldx #(DMA_COUNT + 1)
@guard:
    sta PPUDATA
    dex
    bne @guard
    lda #$28
    jsr set_ppu_addr            ; X = 0
    pla
    pha
    sta VT_DMA_EXT
    lda #(VT_DMA_VRAM | VT_DMA_LEN_16)
    ldx #SRC_LO
    ldy ext_page
    jsr start_dma
    jsr stop_dma
    lda #$28
    ldx #$00
    jsr set_ppu_addr
    lda PPUDATA                 ; buffered read
@read:
    lda PPUDATA
    sta ext_read,x
    inx
    cpx #(DMA_COUNT + 1)
    bne @read

    lda #SRC_LO
    sta ptr_lo
    lda ext_page
    sta ptr_hi
    ldy #0
@count:
    lda ext_read,y
    cmp (ptr_lo),y
    bne @end
    iny
    cpy #DMA_COUNT
    bne @count
    lda ext_read+DMA_COUNT
    cmp #GUARD
    beq @end
    ldy #(DMA_COUNT | TOO_MANY)
@end:
    sty tmp0
    pla
    tax
    lda tmp0
    rts
.endproc

.proc run_test_dmadst
@rerun:
    jsr ppu_off
    jsr probe_dmadst
    DRAW_CHECKS str_dmadst_title, dmadst_checks
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.segment "TEST_RODATA"
str_dmadst_title: .asciiz "TEST 13: DMA COLORS/$412D"
dmadst_checks:
    CHECK "32 TO $3C00", cg_match, {32}
    NOTE  "16 BYTES, $412D = 0 1 2 3:"
    CHECK " FROM $6000", ext_wram, {0, 0, 16, 0}
    CHECK " FROM $0500", ext_ram, {0, 0, 16, 16}
    CHECK " FROM $C000", ext_rom, {0, 0, 16, 16}
    NOTE  " (10: ALL 16. 90: TOO MANY)"
    NOTE  "FROM $6000 WITH $412D = 3:"
    SHOW  " FIRST BYTES", ext_got, 4
    NOTE  " (GOOD: 40414243. OLD: EE)"
    .byte CHECKS_END
