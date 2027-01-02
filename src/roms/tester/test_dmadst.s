; Test 13: DMA into RGB555 colors, 2bpp palettes and OAM, and the VT_WIN_OAM window.
; OAM is read back through OAMDATA; the first row shows whether that works.

.include "tester.inc"

; Source pages, filled by probe_dmadst
LINEAR_SRC   = VT_WRAM          ; byte = address low byte
COLOR_SRC    = VT_WRAM + $100   ; 1, 2, 3...: valid NES colors
OAM_SRC      = VT_WRAM + $200   ; only bits that OAM attribute bytes keep

OAM_KEPT     = %11100011        ; the NES has no attribute bits 2-4
GUARD        = $EE
DMA_COUNT    = 16
TOO_MANY     = $80              ; flag: the byte after DMA_COUNT changed as well

.segment "BSS"
cg_match:       .res 1          ; colors bytes that arrived, of 32
pal_plain:      .res 4          ; PPU $3F00-$3F03 after PPUDATA writes of 1, 2, 3...
pal_read:       .res 8          ; PPU $3F00-$3F07 after a DMA of 1, 2, 3...
oam_plain:      .res 4          ; OAMDATA write and read
oam_window:     .res 4          ; VT_WIN_OAM write, OAMDATA read
ext_vram:       .res 4          ; bytes that arrived with VT_DMA_EXT = 0-3
ext_oam:        .res 4

.segment "TEST_CODE"

.proc probe_dmadst
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    ldx #0
@fill:
    txa
    sta LINEAR_SRC,x
    clc
    adc #1
    sta COLOR_SRC,x
    txa                         ; bits 4-2 move up to 7-5
    and #$1C
    asl a
    asl a
    asl a
    sta tmp0
    txa
    and #$03
    ora tmp0
    sta OAM_SRC,x
    inx
    bne @fill

    jsr probe_colors
    jsr probe_palette
    jsr load_std_palette

    ; --- OAM through OAMDATA and through the CPU window ---
    jsr fill_oam
    ldx #0
    stx OAMADDR
@plain:
    lda oam_marks,x
    sta OAMDATA
    inx
    cpx #4
    bne @plain
@read_plain:
    dex
    stx OAMADDR
    lda OAMDATA
    sta oam_plain,x
    txa
    bne @read_plain

    jsr fill_oam
    ldx #3
@window:
    lda oam_marks,x
    sta VT_WIN_OAM,x
    dex
    bpl @window
    ldx #3
@read_window:
    stx OAMADDR
    lda OAMDATA
    sta oam_window,x
    dex
    bpl @read_window

    ldx #3
@ext:
    jsr probe_ext_vram
    jsr probe_ext_oam
    dex
    bpl @ext
    jsr stop_dma
    jsr clear_oam_buf
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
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

; DMA 32 colors to PPU $3F00 in 2bpp mode, where VT03 loses one byte.
.proc probe_palette
    lda #>PALETTE_BG
    ldx #<PALETTE_BG
    jsr set_ppu_addr
@write:
    inx
    stx PPUDATA
    cpx #32
    bne @write
    lda #>PALETTE_BG
    ldx #<PALETTE_BG
    jsr set_ppu_addr
@read_plain:
    lda PPUDATA                 ; palette reads are not buffered
    and #$3F
    sta pal_plain,x
    inx
    cpx #4
    bne @read_plain

    lda #>PALETTE_BG
    ldx #<PALETTE_BG
    jsr set_ppu_addr
    lda #$0F
    ldx #32
@clear:
    sta PPUDATA
    dex
    bne @clear
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    lda #>PALETTE_BG
    jsr set_ppu_addr            ; X = 0
    lda #(VT_DMA_VRAM | VT_DMA_LEN_32)
    ldy #>COLOR_SRC
    jsr start_dma
    jsr stop_dma
    lda #>PALETTE_BG
    ldx #<PALETTE_BG
    jsr set_ppu_addr
@read:
    lda PPUDATA
    and #$3F
    sta pal_read,x
    inx
    cpx #8
    bne @read
    rts
.endproc

; VRAM DMA with VT_DMA_EXT = X. Keeps X.
.proc probe_ext_vram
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
    ldy #>OAM_SRC
    jsr start_dma
    lda #$28
    jsr set_ppu_addr
    lda PPUDATA                 ; buffered read
@count:
    lda PPUDATA
    cmp OAM_SRC,x
    bne @end
    inx
    cpx #DMA_COUNT
    bne @count
    lda PPUDATA
    cmp #GUARD
    beq @end
    ldx #(DMA_COUNT | TOO_MANY)
@end:
    stx tmp0
    pla
    tax
    lda tmp0
    sta ext_vram,x
    rts
.endproc

; OAM DMA with VT_DMA_EXT = X. Keeps X.
.proc probe_ext_oam
    txa
    pha
    jsr fill_oam
    pla
    pha
    sta VT_DMA_EXT
    ldx #0
    stx OAMADDR
    lda #(VT_DMA_OAM | VT_DMA_LEN_16)
    ldy #>OAM_SRC
    jsr start_dma
    ldx #0
@count:
    stx OAMADDR
    lda OAMDATA
    and #OAM_KEPT
    cmp OAM_SRC,x
    bne @end
    inx
    cpx #DMA_COUNT
    bne @count
    stx OAMADDR
    lda OAMDATA
    and #OAM_KEPT
    cmp #(GUARD & OAM_KEPT)
    beq @end
    ldx #(DMA_COUNT | TOO_MANY)
@end:
    stx tmp0
    pla
    tax
    lda tmp0
    sta ext_oam,x
    rts
.endproc

; Fill 256 bytes of OAM with the guard.
.proc fill_oam
    lda #0
    sta OAMADDR
    tax
    lda #GUARD
@loop:
    sta OAMDATA
    inx
    bne @loop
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
oam_marks:      .byte $20, $41, $82, $C3

str_dmadst_title: .asciiz "TEST 13: DMA TO COLORS/OAM"
dmadst_checks:
    CHECK "32 TO $3C00", cg_match, {32}
    SHOW  "$3F00 BY $2007", pal_plain, 4
    SHOW  "$3F00 BY DMA", pal_read, 4
    SHOW  "$3F04 BY DMA", pal_read+4, 4
    NOTE  " (GOOD: 11020304 15060708)"
    CHECK "OAM BY $2004", oam_plain, {$20, $41, $82, $C3}
    SHOW  "OAM BY $5800", oam_window, 4
    NOTE  " (EEEEE2EE OR SO: NO WINDOW)"
    NOTE  "16 BYTES, $412D = 0 1 2 3:"
    SHOW  " TO VRAM", ext_vram, 4
    SHOW  " TO OAM", ext_oam, 4
    NOTE  " (10: ALL 16. 90: TOO MANY)"
    .byte CHECKS_END
