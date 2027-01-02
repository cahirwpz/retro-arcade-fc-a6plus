; Sprite pictures as guided steps (steps.s); the cards say what each one must show.
; Test 6: extended ROM sprites with 128-sprite OAM, and VT03 16-pixel-wide sprites.
; Test 16: the same stairs from ROM, NTRAM and CHR-RAM. Slow flash cannot hurt RAM tiles.
; Test 17: flips, sizes, BG from ROM with sprites from CHR-RAM, and 9-bit positions.
;          With NTRAM tiles, $2010 = $80 and $201E = $0E, 9-bit positions show nothing.
; Test 18: sprite priority against the BG and other sprites.

.include "tester.inc"

; Steps COUNT, drawn by the scenes from FIRST on. STATUS is the menu position.
.macro SCENE_TEST cards, first, count, known_no, status
    .local show
    RUN_STEPS cards, count, show, 0, known_no
    sta test_status + status
    rts
show:
    clc
    adc #first
    jmp show_scene
.endmacro

.segment "TEST_CODE"

.proc run_test_spr
    SCENE_TEST spr_cards, 0, 6, %111110, 1 ; the A6Plus shows only 6.1 (R27)
.endproc

.proc run_test_ramspr
    SCENE_TEST ramspr_cards, 6, 8, %111, 2 ; flash is too slow for 16.1-16.3 (R27)
.endproc

.proc run_test_sprfeat
    SCENE_TEST sprfeat_cards, 14, 6, 0, 3
.endproc

.proc run_test_prio
    SCENE_TEST prio_cards, 20, 3, %111, 4 ; VT369 is no NES here (R27)
.endproc

.segment "TEST_RODATA"

; --- Scenes: the fields are in scene.s ---
SIZE_16X16   = VT_VID1_SPR_H16 | VT_VID1_SPR_W16
BLUE         = $000C
; Pages of CHR_SPR (main.s) at $8000
TILES_STAIRS = $80
TILES_F      = $82
TILES_SOLID  = $83

; 2bpp sprites from CHR bank 0
.macro NES_SCENE mode1, tile, block, sprites
    .byte VT_VID0_NES, 0, 0, 0, mode1, 0, 0
    .byte 0, 0, 0, tile, block
    .word 0, sprites
.endmacro

; VT_EXT_VID2 for VT_EXT_VID1 = VID1, with VT_VID2_TILEBASE or 0
.define VID2(vid1, base) VT_VID2_EXT | VT_VID2_BIT1 | base | (((vid1) & VT_VID1_SPR_128) * VT_VID2_NEW_SPR)

; Packed sprites from ROM, over a blank 4bpp BG from ROM
.macro ROM_SCENE depth, vid1, mode1, tile, backdrop, sprites
    .byte depth | VT_VID0_BG_4BPP, BANK_CHR_4BPP, BANK_CHR_SPR, vid1, mode1, VID2 {vid1}, VT_VID2_TILEBASE
    .byte 0, 0, 0, 0, tile, 0
    .word backdrop, sprites
.endmacro

; The same with VT_SPR_TILE_SRC = 1, which takes both BG and sprite tiles from NTRAM
.macro NTRAM_SCENE vid1, mode1, tile, sprites
    .byte VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP, BANK_CHR_4BPP, BANK_CHR_SPR, vid1, mode1, VID2 {vid1}, VT_VID2_TILEBASE
    .byte 1, 0, TILES_STAIRS, $34, tile, 0
    .word BLUE, sprites
.endmacro

; 4bpp sprites from CHR-RAM, which replaces bank 0, over a 4bpp BG from ROM
.macro RAM_SCENE vid1, mode1, tiles, tile, block, backdrop, sprites
    .byte VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP, BANK_CHR_4BPP, 0, vid1, mode1, VID2 {vid1}, VT_VID2_TILEBASE
    .byte 0, VT_BANK_CHRRAM, tiles, $61, tile, block
    .word backdrop, sprites
.endmacro

; 4bpp sprites without a BG, as in the stock loader
.macro STOCK_SCENE vid1, ntram, bank_mode, tiles, target, tile, sprites
    .byte VT_VID0_SPR_4BPP, 0, 0, vid1, VT_PPU_COLCOMP, VID2 {vid1}, 0
    .byte ntram, bank_mode, tiles, target, tile, 0
    .word BLUE, sprites
.endmacro

; Games use the register values of 6.2-6.4 (R20, R19, R21). 8bpp sprites vanish with
; VT_PPU_MODE1 = $80 (R27).
scenes:
    NES_SCENE    VT_PPU_COLCOMP, TILE_FRAME, 0, frames                     ; 6.1
    ROM_SCENE    VT_VID0_SPR_4BPP, VT_VID1_SPR_128, $80, 0, BLUE, rows_128
    ROM_SCENE    VT_VID0_SPR_8BPP, VT_VID1_SPR_128, $9E, 1, $300C, rows_128
    ROM_SCENE    VT_VID0_SPR_8BPP, VT_VID1_SPR_128 | SIZE_16X16, $86, 1, $0180, rows_128
    ROM_SCENE    VT_VID0_SPR_4BPP, VT_VID1_SPR_128 | SIZE_16X16, $86, 1, $018C, rows_128
    NES_SCENE    VT_PPU_COLCOMP | VT_PPU_SP16EN | VT_PPU_PIX16EN, TILE_FRAME, 0, wide

    ROM_SCENE    VT_VID0_SPR_4BPP, 0, $80, 0, BLUE, rows_64                ; 16.1
    ROM_SCENE    VT_VID0_SPR_4BPP, SIZE_16X16, $86, 1, BLUE, rows_64
    STOCK_SCENE  VT_VID1_SPR_128 | SIZE_16X16, 0, 0, 0, 0, 63, rows_128 ; as 16.8
    NTRAM_SCENE  0, $80, 0, rows_64                                        ; as 16.1
    NTRAM_SCENE  VT_VID1_SPR_128, $80, 0, rows_128                         ; as 6.2
    NTRAM_SCENE  VT_VID1_SPR_128 | SIZE_16X16, $86, 1, rows_128            ; as 6.5
    STOCK_SCENE  0, 0, VT_BANK_CHRRAM, TILES_STAIRS, $61, 8, rows_64
    STOCK_SCENE  VT_VID1_SPR_128 | SIZE_16X16, 0, VT_BANK_CHRRAM, TILES_STAIRS, $61, 3, rows_128

    STOCK_SCENE  SIZE_16X16, 1, 0, TILES_F, $34, 0, flips                  ; 17.1
    STOCK_SCENE  VT_VID1_SPR_W16, 1, 0, TILES_F, $34, 0, halves_16x8
    STOCK_SCENE  VT_VID1_SPR_H16, 1, 0, TILES_F, $34, 2, halves_8x16
    RAM_SCENE    SIZE_16X16, $80, TILES_F, 2, 5, BLUE, over_block
    RAM_SCENE    VT_VID1_SPR_128 | VT_VID1_SPR_NEG | SIZE_16X16, $86, TILES_F, 2, 0, BLUE, negative
    RAM_SCENE    VT_VID1_SPR_128 | VT_VID1_SPR_NEG, $80, TILES_STAIRS, 8, 0, BLUE, negative

    NES_SCENE    VT_PPU_COLCOMP, TILE_SOLID1, TILE_SOLID1, priority        ; 18.1
    RAM_SCENE    0, $80, TILES_SOLID, 8, 1, LIGHT_BLUE, priority
    RAM_SCENE    VT_VID1_SPR_128, $80, TILES_SOLID, 8, 1, LIGHT_BLUE, priority

; --- Sprite lists: Y, tile, attributes, X ---
; Rows of 1, 2, 4, 8 and 16 sprites show whether crowded lines lose data. They start at
; the right, as the left edge may be hard to see. With PAD = 1, row n starts at sprite
; 16 * n, so the last one needs more than 64 sprites.
.macro SPRITE_ROWS pad
    .repeat 5, row
        .repeat 16, col
            .if col < 1 << row
                .byte 40 + 32 * row, 0, row & 3, 233 - 15 * col
            .elseif pad
                .byte $F8, 0, 0, 0
            .endif
        .endrepeat
    .endrepeat
    .byte LIST_END
.endmacro
rows_64:    SPRITE_ROWS 0
rows_128:   SPRITE_ROWS 1

frames:
    .repeat 16, i
        .byte 64 + 16 * (i / 8), 0, i & 3, 40 + 16 * (i & 7)
    .endrepeat
    .byte LIST_END
wide:
    .repeat 7, i
        .byte 96, 0, i & 3, 24 + 32 * i
    .endrepeat
    .byte LIST_END

flips:
    .byte 100, 0, 0, 72
    .byte 100, 0, SPR_FLIP_H, 104
    .byte 100, 0, SPR_FLIP_V, 136
    .byte 100, 0, SPR_FLIP_H | SPR_FLIP_V, 168
    .byte LIST_END
halves_16x8:                    ; joined, then apart
    .byte 100, 0, 0, 88, 108, 1, 0, 88
    .byte 92, 0, 0, 152, 116, 1, 0, 152
    .byte LIST_END
halves_8x16:
    .byte 100, 0, 0, 88, 100, 1, 0, 96
    .byte 100, 0, 0, 144, 100, 1, 0, 168
    .byte LIST_END
negative:                       ; X = -4, Y = -4, then a plain one and palette 4
    .byte 100, 0, $40, $FC
    .byte $FC, 0, $80, 120
    .byte 100, 0, 0, 104
    .byte 100, 0, $20, 136
    .byte LIST_END
over_block:                     ; across the right edge of the block, and beside it
    .byte 100, 0, 0, 72
    .byte 100, 0, 0, 104
    .byte 100, 0, 0, 152
    .byte LIST_END

; A 16x24 square of color TILE (0 = red, 2 = white) made of 8x8 sprites
.macro SQUARE left, top, tile, attr
    .repeat 6, i
        .byte top + 8 * (i / 2), tile, attr, left + 8 * (i & 1)
    .endrepeat
.endmacro
; Each pair overlaps by 8 pixels. Left: over the block. Right: over the backdrop.
priority:
    SQUARE 64, 72, 0, SPR_BEHIND | 1 ; top: red first, behind the BG
    SQUARE 176, 72, 0, SPR_BEHIND | 1
    SQUARE 72, 72, 2, 1
    SQUARE 184, 72, 2, 1
    SQUARE 72, 128, 2, 1        ; bottom: white first
    SQUARE 184, 128, 2, 1
    SQUARE 64, 128, 0, SPR_BEHIND | 1
    SQUARE 176, 128, 0, SPR_BEHIND | 1
    .byte LIST_END

; --- Cards ---
spr_cards:      .addr card_s0, card_s1, card_s2, card_s3, card_s4, card_s5
card_s0:
    .byte "6.1 STANDARD SPRITES", CARD_NL, CARD_NL
    .byte "2 ROWS OF 8 SMALL SQUARES", CARD_NL
    .byte "WITH A BORDER.", CARD_NL
    .byte "INSIDE, LEFT TO RIGHT:", CARD_NL
    .byte " BLACK, RED, BLUE, MAGENTA,", CARD_NL
    .byte " THEN THE SAME AGAIN", 0
card_s1:
    .byte "6.2 8X8 4BPP SPRITES", CARD_NL
    .byte CARD_NL
    .byte "DARK BLUE SCREEN. ROWS OF", CARD_NL
    .byte "1, 2, 4, 8 AND 16 STAIRS:", CARD_NL
    .byte " #", CARD_NL
    .byte " ##", CARD_NL
    .byte " ###", CARD_NL
    .byte " ####", CARD_NL
    .byte "COLORS: WHITE, YELLOW, CYAN,", CARD_NL
    .byte "GREEN, WHITE", CARD_NL
    .byte CARD_NL
    .byte "THE A6PLUS SHOWS CASTLE", CARD_NL
    .byte "WALLS: SEE DOCS/SPRITES.MD", 0
card_s2:
    .byte "6.3 8X8 8BPP SPRITES", CARD_NL
    .byte CARD_NL
    .byte "PURPLE SCREEN.", CARD_NL
    .byte "AS 6.2, BUT ALL CYAN", 0
card_s3:
    .byte "6.4 16X16 8BPP SPRITES", CARD_NL
    .byte CARD_NL
    .byte "DARK GREEN SCREEN.", CARD_NL
    .byte "AS 6.2, BUT TWICE AS LARGE", CARD_NL
    .byte "AND ALL WHITE", 0
card_s4:
    .byte "6.5 16X16 4BPP SPRITES", CARD_NL
    .byte CARD_NL
    .byte "TEAL SCREEN.", CARD_NL
    .byte "AS 6.2, BUT TWICE AS LARGE", 0
card_s5:
    .byte "6.6 VT03 WIDE SPRITES", CARD_NL, CARD_NL
    .byte "1 ROW OF 7 BORDERED SHAPES,", CARD_NL
    .byte "TWICE AS WIDE AS IN 6.1.", CARD_NL, CARD_NL
    .byte "SMALL SQUARES: NO WIDE MODE", 0

ramspr_cards:   .addr card_r0, card_r1, card_r2, card_r3, card_r4, card_r5, card_r6, card_r7
.macro STAIRS_CARD title, text
    .byte title, CARD_NL, CARD_NL
    .byte "1, 2, 4, 8 AND 16 WHOLE", CARD_NL
    .byte text, CARD_NL, CARD_NL
    .byte " #", CARD_NL, " ##", CARD_NL, " ###", CARD_NL, " ####", CARD_NL, CARD_NL
    .byte "NO GAPS, STRIPES OR MISSING", CARD_NL, "STAIRS", 0
.endmacro
card_r0: STAIRS_CARD "16.1 ROM 8X8 4BPP", "SMALL STAIRS, 5 ROWS:"
card_r1: STAIRS_CARD "16.2 ROM 16X16 4BPP", "LARGE STAIRS, 5 ROWS:"
card_r2: STAIRS_CARD "16.3 ROM 16X16, 128", "LARGE STAIRS, 5 ROWS:"
card_r3: STAIRS_CARD "16.4 NTRAM 8X8", {"SMALL STAIRS, 5 ROWS, ON", CARD_NL, "A BACKGROUND OF STAIRS:"}
card_r4: STAIRS_CARD "16.5 NTRAM 8X8, 128 SPR", {"SMALL STAIRS, 5 ROWS, ON", CARD_NL, "A BACKGROUND OF STAIRS:"}
card_r5: STAIRS_CARD "16.6 NTRAM 16X16, 128", {"LARGE STAIRS, 5 ROWS, ON", CARD_NL, "A BACKGROUND OF STAIRS:"}
card_r6: STAIRS_CARD "16.7 CHR-RAM 8X8", "SMALL STAIRS, 5 ROWS:"
card_r7: STAIRS_CARD "16.8 CHR-RAM 16X16, 128", "LARGE STAIRS, 5 ROWS:"

sprfeat_cards:  .addr card_f0, card_f1, card_f2, card_f3, card_f4, card_f5
card_f0:
    .byte "17.1 FLIPS", CARD_NL, CARD_NL
    .byte "4 BLACK F IN WHITE FRAMES.", CARD_NL
    .byte "LEFT TO RIGHT: NORMAL,", CARD_NL
    .byte "MIRRORED, UPSIDE DOWN,", CARD_NL
    .byte "TURNED BY HALF", 0
card_f1:
    .byte "17.2 16X8 SPRITES", CARD_NL, CARD_NL
    .byte "LEFT: A WHOLE F.", CARD_NL
    .byte "RIGHT: ITS TOP HALF ABOVE", CARD_NL
    .byte "ITS BOTTOM HALF, WITH A GAP", 0
card_f2:
    .byte "17.3 8X16 SPRITES", CARD_NL, CARD_NL
    .byte "LEFT: A WHOLE F.", CARD_NL
    .byte "RIGHT: ITS LEFT AND RIGHT", CARD_NL
    .byte "HALF, WITH A GAP", 0
card_f3:
    .byte "17.4 ROM BG, RAM SPRITES", CARD_NL, CARD_NL
    .byte "A LARGE GREEN BOX.", CARD_NL
    .byte "3 WHOLE F: INSIDE IT, ACROSS", CARD_NL
    .byte "ITS RIGHT EDGE, AND BESIDE", CARD_NL
    .byte "IT", 0
card_f4:
    .byte "17.5 9-BIT POSITION 16X16", CARD_NL, CARD_NL
    .byte "F CUT OFF AT THE LEFT EDGE,", CARD_NL
    .byte "F CUT OFF AT THE TOP EDGE.", CARD_NL
    .byte "MIDDLE: F IN A WHITE FRAME,", CARD_NL
    .byte "F IN A RED FRAME", 0
card_f5:
    .byte "17.6 9-BIT POSITION, 8X8", CARD_NL, CARD_NL
    .byte "SMALL STAIRS, WHERE 17.5 HAS", CARD_NL
    .byte "ITS F: 3 WHITE, 1 RED", 0

prio_cards:     .addr card_p0, card_p1, card_p2
.macro PRIORITY_CARD title
    .byte title, CARD_NL, CARD_NL
    .byte "WIDTH OF THE COLORED BARS:", CARD_NL, CARD_NL
    .byte "ON THE BLACK BOX:", CARD_NL
    .byte " TOP:    WHITE 1", CARD_NL
    .byte " BOTTOM: WHITE 2", CARD_NL
    .byte "BESIDE IT:", CARD_NL
    .byte " TOP:    RED 2, WHITE 1", CARD_NL
    .byte " BOTTOM: RED 1, WHITE 2", CARD_NL, CARD_NL
    .byte "THIS IS WHAT A NES SHOWS.", CARD_NL
    .byte "A6PLUS: WHITE 2, RED 1", 0
.endmacro
card_p0: PRIORITY_CARD "18.1 PRIORITY, 2BPP"
card_p1: PRIORITY_CARD "18.2 PRIORITY, CHR-RAM"
card_p2: PRIORITY_CARD "18.3 PRIORITY, 128 SPR"
