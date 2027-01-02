; Test 20: BG maps with more than 256 tiles, high resolution, CHR-RAM and VT03 4bpp.
; Test 21: VT_EXT_VID2 bits whose role is unknown.
; Guided steps (steps.s): the cards say what each picture must show.

.include "tester.inc"

BAR_TILE     = $88              ; main.s has bars for all four values of tile bits 9-8
HIRES_TILE   = 4                ; the picture; solid letter, box and screen tiles follow
VT03_COLOR   = $7C1F            ; magenta
VID2_ROM     = VT_VID2_EXT | VT_VID2_BIT1 | VT_VID2_TILEBASE ; $0B

.segment "TEST_CODE"

.proc run_test_bg
    RUN_STEPS bg_cards, 8, show_background, 0, 0
    sta test_status+5
    rts
.endproc

.proc run_test_vid2
    SCENE_TEST vid2_cards, vid2_scenes, 3, 0, 6
.endproc

; Load scene A, then let its draw routine fill nametable 2 and turn the screen on.
.proc show_background
    pha
    ldx #<bg_scenes
    ldy #>bg_scenes
    jsr set_scene
    pla
    asl a
    tax
    lda draw_vec+1,x
    pha
    lda draw_vec,x
    pha
    rts
.endproc

; 8-bit entries; each attribute field gives tile bits 9-8 of 2x2 tiles.
.proc draw_10bit
    lda #0
    jsr draw_bars               ; X = 0
@attribute:
    txa
    lsr a
    and #$03
    tay
    lda bar_attributes,y
    sta PPUDATA
    inx
    cpx #64
    bne @attribute
    jmp scene_on
.endproc

; Two 16-bit maps of 2 KiB: the bars in reverse at PPU $2000, and as in 20.1 at $2800.
; Bit 0 of PPUCTRL selects the map, as in a game (R20).
.proc draw_16bit_first
    lda #0
    beq draw_16bit
.endproc

.proc draw_16bit_second
    lda #1
    ; fall through
.endproc

.proc draw_16bit
    pha
    lda #VT_MIRROR_V
    sta VT_MIRROR
    lda #$01
    sta VT_NT_FORMAT
    ldy #0
    lda #$03
    jsr @map
    ldy #NT2_ROW
    lda #$00
    jsr @map
    pla
    jmp scene_on_ctrl
@map:                           ; A = XOR mask of the bar number, Y = first row
    sta tmp1
    jsr first_entry_of
@entry:
    lda #BAR_TILE
    sta PPUDATA
    txa
    lsr a
    lsr a
    lsr a
    and #$03
    eor tmp1
    sta PPUDATA
    inx
    bne @entry
    dey
    bne @entry
    rts
.endproc

; A large F made of solid tiles, so that lost or scrambled data stands out
.proc draw_hires
    lda #(hires_tiles - f_tiles)
    jsr draw_large_f
    ldx #8
@small:                         ; 4 cells with the whole picture, in a row of their own
    txa
    pha
    ldy #(NT2_ROW + 25)
    jsr set_cursor
    lda #HIRES_TILE
    sta PPUDATA
    pla
    clc
    adc #4
    tax
    cpx #24
    bne @small
    jmp scene_on
.endproc

.proc draw_4bpp_ram
    lda #(ram4_tiles - f_tiles)
    jsr draw_large_f
    jmp scene_on
.endproc

.proc draw_8bpp_ram
    lda #(ram8_tiles - f_tiles)
    jsr draw_large_f
    jmp scene_on
.endproc

; Draw the F with the screen, letter and box tiles at f_tiles + A.
.proc draw_large_f
    sta tmp1
    tay
    lda f_tiles,y
    pha
    jsr first_entry
    pla
@fill:
    sta PPUDATA
    inx
    bne @fill
    dey
    bne @fill
    sty tmp0                    ; cell
@row:
    lda tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc #(NT2_ROW + 7)
    tay
    ldx #8
    jsr set_cursor
    ldx tmp0
@cell:
    lda large_f,x
    clc
    adc tmp1
    tay
    lda f_tiles,y
    sta PPUDATA
    inx
    txa
    and #$0F
    bne @cell
    stx tmp0
    txa
    bne @row
    rts
.endproc

; Colors 32-127 need bitplanes 2 or 3; make them magenta.
.proc draw_vt03
    lda #4
    jsr draw_bars
    lda #<VT03_COLOR
    ldx #<PPU_SPLIT_PAL_LO + 32
    jsr @fill
    lda #>VT03_COLOR
    ldx #<PPU_SPLIT_PAL_HI + 32
    jsr @fill
    jmp scene_on
@fill:
    bit PPUSTATUS
    ldy #>PPU_SPLIT_PAL_LO
    sty PPUADDR
    stx PPUADDR
    ldx #96
@color:
    sta PPUDATA
    dex
    bne @color
    rts
.endproc

; Fill nametable 2 with 4 bars of 8 columns, from the tiles at bar_tiles + A.
.proc draw_bars
    sta tmp1
    jsr first_entry
    sty tmp0
@tile:
    txa
    lsr a
    lsr a
    lsr a
    and #$03
    ora tmp1
    tay
    lda bar_tiles,y
    sta PPUDATA
    inx
    bne @tile
    dec tmp0
    bne @tile
    rts
.endproc

; Aim PPUDATA at nametable 2. X and Y count its 960 entries; X & 31 is the column.
.proc first_entry
    ldy #NT2_ROW
    ; fall through
.endproc

; The same from row Y on
.proc first_entry_of
    ldx #0
    jsr set_cursor
    ldx #<-960
    ldy #4
    rts
.endproc

; --- Scenes: the fields are in scene.s. This data fits better here than in PRG_HI. ---
.macro BG_SCENE vid0, base0, mode1, vid2, bank_mode, tiles, block
    .byte vid0, base0, 0, 0, mode1, vid2, 0
    .byte bank_mode, tiles, $61, 0, block
    .word BLUE, no_sprites
.endmacro
bg_scenes:
    .repeat 3
        BG_SCENE $11, BANK_CHR_4BPP, $80, VID2_ROM, 0, 0, 0
    .endrepeat
    BG_SCENE $E6, BANK_CHR_SPR, $9E, VID2_ROM | VT_VID2_BIT4, 0, 0, 0 ; as in a game (R19)
    BG_SCENE $E6 & ~VT_VID0_BIT6, BANK_CHR_SPR, $9E, VID2_ROM | VT_VID2_BIT4, 0, 0, 0
    BG_SCENE $11, 0, $80, VID2_ROM, VT_BANK_CHRRAM, TILES_SOLID, 0
    BG_SCENE $22, 0, $9E, VID2_ROM, VT_BANK_CHRRAM, TILES_SOLID, 0
    .byte VT_VID0_NES, 0, 0, 0, VT_PPU_COLCOMP | VT_PPU_SP16EN | VT_PPU_BK16EN, 0, 0
    .byte 0, 0, 0, TILE_VT03_15, 0
    .word 0, vt03_sprites
draw_vec:
    .word draw_10bit - 1, draw_16bit_first - 1, draw_16bit_second - 1, draw_hires - 1, draw_hires - 1
    .word draw_4bpp_ram - 1, draw_8bpp_ram - 1, draw_vt03 - 1

; 17.4 with other bits: BG from ROM and 16x16 sprites from CHR-RAM
.macro VID2_SCENE vid1, vid2
    .byte VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP, BANK_CHR_4BPP, 0, SIZE_16X16 | vid1, $80, vid2, 0
    .byte VT_BANK_CHRRAM, TILES_F, $61, 2, 5
    .word BLUE, over_block
.endmacro
vid2_scenes:
    VID2_SCENE 0, VID2_ROM & ~VT_VID2_BIT1
    VID2_SCENE VT_VID1_SPR_128, VID2_ROM & ~VT_VID2_BIT1 | VT_VID2_NEW_SPR
    VID2_SCENE 0, VID2_ROM | VT_VID2_BIT4

vt03_sprites:
    .byte 100, 0, 0, 24, 100, 0, 0, 88
no_sprites:
    .byte LIST_END

bar_tiles:      .res 4, BAR_TILE
                .byte TILE_SOLID1, TILE_SOLID2, TILE_SOLID3, TILE_VT03_15
bar_attributes: .byte $00, $55, $AA, $FF
; Screen, letter and box tiles of the large F
f_tiles:
hires_tiles:    .byte HIRES_TILE + 3, HIRES_TILE + 1, HIRES_TILE + 2
ram4_tiles:     .byte 0, 8, 10  ; the CHR-RAM tiles start at $6100
ram8_tiles:     .byte 0, 4, 5
large_f:                        ; 16x16 cells: 0 = screen, 1 = letter, 2 = box
.repeat 256, cell
    .if .strat(PICTURE, cell) & $0F = PIC_LETTER
        .byte 1
    .elseif .strat(PICTURE, cell) & $0F = PIC_FRAME
        .byte 0
    .else
        .byte 2
    .endif
.endrepeat

; --- Cards ---
bg_cards:       .addr card_b0, card_b1, card_b2, card_b3, card_b4, card_b5, card_b6, card_b7
card_b0:
    .byte "20.1 10-BIT TILE NUMBERS", CARD_NL, CARD_NL
    .byte "4 WIDE BARS, LEFT TO RIGHT:", CARD_NL
    .byte " BLUE, WHITE, GREEN, YELLOW", CARD_NL, CARD_NL
    .byte "ALL BLUE: ONLY 8 BITS WORK", 0
card_b1:
    .byte "20.2 16-BIT TILE NUMBERS", CARD_NL, CARD_NL
    .byte "THE BARS OF 20.1 IN REVERSE:", CARD_NL
    .byte " YELLOW, GREEN, WHITE, BLUE", 0
card_b2:
    .byte "20.3 SECOND 16-BIT MAP", CARD_NL, CARD_NL
    .byte "THE BARS OF 20.1:", CARD_NL
    .byte " BLUE, WHITE, GREEN, YELLOW", 0
card_b3:
    .byte "20.4 HIGH RESOLUTION", CARD_NL, CARD_NL
    .byte "WHITE SCREEN WITH A LARGE", CARD_NL
    .byte "BLUE F ON A BLACK BOX.", CARD_NL
    .byte "BELOW IT: 4 SMALL F WITH THE", CARD_NL
    .byte "SAME COLORS, EACH WHOLE", 0
card_b4:
    .byte "20.5 THE SAME, $A6", CARD_NL, CARD_NL
    .byte "AS 20.4, WITHOUT $201C BIT 6", 0
card_b5:
    .byte "20.6 4BPP FROM CHR-RAM", CARD_NL, CARD_NL
    .byte "A LARGE RED F ON A CYAN BOX.", CARD_NL
    .byte "PLAIN BLUE AROUND IT", 0
card_b6:
    .byte "20.7 8BPP FROM CHR-RAM", CARD_NL, CARD_NL
    .byte "AS 20.6", 0
card_b7:
    .byte "20.8 VT03 4BPP PLANES", CARD_NL, CARD_NL
    .byte "4 WIDE BARS, LEFT TO RIGHT:", CARD_NL
    .byte " BLACK, WHITE, YELLOW,", CARD_NL
    .byte " MAGENTA", CARD_NL
    .byte "ON THE FIRST TWO BARS: ONE", CARD_NL
    .byte "SMALL MAGENTA SQUARE EACH", 0

vid2_cards:     .addr card_v0, card_v1, card_v2
.macro VID2_CARD title
    .byte title, CARD_NL, CARD_NL
    .byte "AS 17.4: A LARGE GREEN BOX", CARD_NL
    .byte "AND 3 WHOLE F: INSIDE IT,", CARD_NL
    .byte "ACROSS ITS RIGHT EDGE, AND", CARD_NL
    .byte "BESIDE IT", 0
.endmacro
card_v0: VID2_CARD "21.1 BIT 1 CLEAR, $09"
card_v1: VID2_CARD "21.2 BIT 1 CLEAR, $0D"
card_v2: VID2_CARD "21.3 BIT 4 SET, $1B"
