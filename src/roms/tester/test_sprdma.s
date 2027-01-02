; Test 22: fast ways to write sprites and colors, which cannot be read back. Most
; pictures are a large digit made of 40-60 sprites, so a wrong upload breaks it. It is
; the number of the picture, so none can pass for another.
; Guided steps (steps.s): the cards say what each picture must show.

.include "tester.inc"

SPR_COPY     = VT_WRAM + $1010  ; unaligned copy of the sprite table
VID2_RAM     = VT_VID2_EXT | VT_VID2_BIT1 | VT_VID2_TILEBASE

.segment "TEST_CODE"

.proc run_test_sprdma
    RUN_STEPS sprdma_cards, 7, show_sprdma, 0, 0
    sta test_status+8
    rts
.endproc

.proc show_sprdma
    SHOW_DRAWN sprdma_scenes, sprdma_vec
.endproc

; Move the sprites that set_scene has uploaded to SPR_COPY and hide them on screen.
.proc stash_sprites
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    ldx #0
@copy:
    lda OAM_BUF,x
    sta SPR_COPY,x
    lda OAM_BUF+$100,x
    sta SPR_COPY+$100,x
    inx
    bne @copy
    jsr hide_sprites
    jmp send_oam
.endproc

; CPU writes to VT_WIN_OAM
.proc upload_window
    jsr stash_sprites
    ldx #0
@low:
    lda SPR_COPY,x
    sta VT_WIN_OAM,x
    inx
    bne @low
    jsr is_planar
    beq @done
    ldx #0
@high:
    lda SPR_COPY+$100,x
    sta VT_WIN_OAM+$100,x
    inx
    bne @high
@done:
    jmp scene_on
.endproc

; One DMA from an unaligned address
.proc upload_unaligned
    jsr stash_sprites
    jsr prepare_oam_dma
    lda #(VT_DMA_OAM | VT_DMA_LEN_256)
    ldx #<SPR_COPY
    ldy #>SPR_COPY
    jsr start_dma
    jsr stop_dma
    jmp scene_on
.endproc

; Two DMAs of 128 bytes. If the length is ignored, the second one overwrites the first.
.proc upload_halves
    jsr stash_sprites
    jsr prepare_oam_dma
    lda #(VT_DMA_OAM | VT_DMA_LEN_128)
    ldx #<SPR_COPY
    ldy #>SPR_COPY
    jsr start_dma
    lda #(VT_DMA_OAM | VT_DMA_LEN_128)
    ldx #<(SPR_COPY + $80)
    ldy #>(SPR_COPY + $80)
    jsr start_dma
    jsr stop_dma
    jmp scene_on
.endproc

.proc prepare_oam_dma
    lda #0
    sta OAMADDR
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    rts
.endproc

; 512 bytes with two OAMDMA writes in a row, as games do (R19-R21)
.proc upload_two_pages
    jsr stash_sprites
    jsr build_oam
    lda #0
    sta VT_SPR_HIGH
    sta OAMADDR
    ldx #>OAM_BUF
    stx OAMDMA
    inx
    stx OAMDMA
    jmp scene_on
.endproc

; DMA of 32 palette bytes to PPU $3F00. VT03 skips one byte here (R1, R14).
.proc upload_palette
    lda #4
    jsr draw_bars
    ldx #31
@copy:
    txa
    and #$0F
    tay
    lda nes_colors,y
    sta DMA_BUF,x
    dex
    bpl @copy
    lda #>PALETTE_BG
    ldy #VT_DMA_LEN_32
    jsr dma_colors
    jmp scene_on
.endproc

; DMA of two sprite palettes to PPU $3E00
.proc upload_cgram
    ldx #63
@copy:
    txa
    and #$1F
    tay
    lda rgb_colors,y
    sta DMA_BUF,x
    dex
    bpl @copy
    lda #>(PPU_CGRAM + $200)
    ldy #VT_DMA_LEN_64
    jsr dma_colors
    jmp scene_on
.endproc

; DMA from DMA_BUF to PPU page A with length bits Y.
.proc dma_colors
    ldx #0
    jsr set_ppu_addr
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT
    tya
    ora #VT_DMA_VRAM
    ldx #<DMA_BUF
    ldy #>DMA_BUF
    jsr start_dma
    jsr stop_dma
    lda #$20                    ; keep PPUADDR out of the palette
    ldx #0
    jmp set_ppu_addr
.endproc

; --- Data, which fits better here than in PRG_HI. Fields: scene.s ---
.macro NES_DIGIT sprites
    .byte VT_VID0_NES, 0, 0, 0, VT_PPU_COLCOMP, 0, 0
    .byte 0, 0, 0, TILE_SOLID3, 0
    .word 0, sprites
.endmacro
.macro RAM_DIGIT vid1, vid2, sprites
    .byte VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP, BANK_CHR_4BPP, 0, vid1, $80, vid2, 0
    .byte VT_BANK_CHRRAM, TILES_SOLID, $61, 10, 0
    .word BLUE, sprites
.endmacro
sprdma_scenes:
    NES_DIGIT digit_1
    RAM_DIGIT VT_VID1_SPR_128, VID2_RAM | VT_VID2_NEW_SPR, digit_2
    NES_DIGIT digit_3
    NES_DIGIT digit_4
    RAM_DIGIT VT_VID1_SPR_128, VID2_RAM | VT_VID2_NEW_SPR, digit_5
    .byte VT_VID0_NES, 0, 0, 0, 0, 0, 0
    .byte 0, 0, 0, 0, 0
    .word 0, no_sprites
    RAM_DIGIT 0, VID2_RAM, digit_7
sprdma_vec:
    .word upload_window - 1, upload_window - 1, upload_unaligned - 1, upload_halves - 1
    .word upload_two_pages - 1, upload_palette - 1, upload_cgram - 1

; 8x10 cells of one sprite each. A line has 8 sprites at most, the limit in 2bpp.
.macro DIGIT_ROWS row, cells    ; two equal rows
    .repeat 16, i
        .if (cells) & ($80 >> (i & 7))
            .byte 72 + 8 * (2 * row + i / 8), 0, 1, 96 + 8 * (i & 7)
        .endif
    .endrepeat
.endmacro
.macro DIGIT row0, row1, row2, row3, row4
    DIGIT_ROWS 0, row0
    DIGIT_ROWS 1, row1
    DIGIT_ROWS 2, row2
    DIGIT_ROWS 3, row3
    DIGIT_ROWS 4, row4
    .byte LIST_END
.endmacro
digit_1:    DIGIT %00111000, %11111000, %00111000, %00111000, %11111111
digit_2:    DIGIT %11111111, %00000111, %11111111, %11100000, %11111111
digit_3:    DIGIT %11111111, %00000111, %11111111, %00000111, %11111111
digit_4:    DIGIT %11100111, %11100111, %11111111, %00000111, %00000111
digit_5:    DIGIT %11111111, %11100000, %11111111, %00000111, %11111111
digit_7:    DIGIT %11111111, %00000111, %00000111, %00000111, %00000111

nes_colors:     .byte $02, $16, $30, $2A, $28 ; blue, red, white, green, yellow
                .res 11, $0F
rgb_colors:     .word $0000, $001F, $7C00, $03E0, $7FE0 ; color 3 is green
                .res 2 * 11, $00

; --- Cards ---
sprdma_cards:   .addr card_d0, card_d1, card_d2, card_d3, card_d4, card_d5, card_d6
.macro DIGIT_CARD title, digit
    .byte title, CARD_NL, CARD_NL
    .byte "A LARGE WHITE ", digit, " ON BLUE,", CARD_NL
    .byte "WHOLE AND WITHOUT EXTRA", CARD_NL
    .byte "SQUARES", 0
.endmacro
card_d0: DIGIT_CARD "22.1 WINDOW $5800", "1"
card_d1: DIGIT_CARD "22.2 WINDOW, 128 SPRITES", "2"
card_d2: DIGIT_CARD "22.3 UNALIGNED DMA", "3"
card_d3: DIGIT_CARD "22.4 DMA IN TWO HALVES", "4"
card_d4: DIGIT_CARD "22.5 DMA OF 128 SPRITES", "5"
card_d5:
    .byte "22.6 COLOR DMA TO $3F00", CARD_NL, CARD_NL
    .byte "4 WIDE BARS, LEFT TO RIGHT:", CARD_NL
    .byte " RED, WHITE, GREEN, BLUE", CARD_NL, CARD_NL
    .byte "WHITE, GREEN, YELLOW, RED:", CARD_NL
    .byte " ONE BYTE IS LOST, AS ON VT03", 0
card_d6:
    .byte "22.7 COLOR DMA TO $3E00", CARD_NL, CARD_NL
    .byte "A LARGE GREEN 7 ON BLUE.", CARD_NL, CARD_NL
    .byte "WHITE 7: THE DMA FAILED", 0
