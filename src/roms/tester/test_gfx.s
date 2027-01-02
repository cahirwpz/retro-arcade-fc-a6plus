; Test 5: VT369 RGB555, packed 4bpp (RAM & ROM), and packed 8bpp BG graphics.
; Guided steps (steps.s): the cards say what each mode must show.

.include "tester.inc"

.segment "TEST_CODE"

.proc run_test_gfx
    RUN_STEPS gfx_cards, 4, apply_gfx_mode, 0, 0
    sta test_status+0
    rts
.endproc

; Reset extended video state and render mode A (0..3).
.proc apply_gfx_mode
    sta sub_mode
    jsr restore_safe_state
    lda sub_mode
    beq @m0
    cmp #1
    beq @m1
    cmp #2
    beq @m2
    jmp gfx_mode3_8bpp_rom
@m0:
    jmp gfx_mode0_rgb555
@m1:
    jmp gfx_mode1_4bpp_ram
@m2:
    jmp gfx_mode2_4bpp_rom
.endproc

; Select extended packed BG: A = $201C value, X = BG tile base ($2020, 8 KiB units).
; Call before loading $5000-$53FF, which is linear only while $201E b3 = 1 (R14).
.proc set_ext_bg
    sta VT_EXT_VID0
    stx VT_TILE_BASE0
    lda #$00
    sta VT_TILE_BASE1
    sta VT_EXT_VID1
    sta VT_SPR_TILE_SRC
    lda #VT_PPU_COLCOMP
    sta VT_PPU_MODE1
    lda #(VT_VID2_EXT | VT_VID2_BIT1 | VT_VID2_TILEBASE) ; $0B, as in bank_7f page 1
    sta VT_EXT_VID2
    rts
.endproc

; ----------------------------------------------------------------------------
; Mode 0: 2bpp BG with $2010 = $80 only ($201E = 0) and the split $3F00/$3F80
; palette. Blocks show $001F, $03E0 and $7C00: blue, green, red if RGB555.
; ----------------------------------------------------------------------------
.proc gfx_mode0_rgb555
    jsr clear_screen
    PRINT_STR 2, 2, str_g0_title
    PRINT_STR 3, 2, str_g_rule
    PRINT_STR 6, 4, str_g0_cols

    ; Fill 3 color blocks (4x4 tiles) on rows 8-11 using BG palette 1.
    ; Cols 4-7 = color 1 ($001F), 12-15 = color 2 ($03E0), 20-23 = color 3 ($7C00).
    lda #8
    sta tmp0
@row:
    ldy tmp0
    ldx #4
    jsr set_cursor
    lda #TILE_SOLID1
    jsr put_4tiles
    ldy tmp0
    ldx #12
    jsr set_cursor
    lda #TILE_SOLID2
    jsr put_4tiles
    ldy tmp0
    ldx #20
    jsr set_cursor
    lda #TILE_SOLID3
    jsr put_4tiles
    inc tmp0
    lda tmp0
    cmp #12
    bcc @row

    ; Set attribute bytes for rows 8-11 (attr row 2 = $23D0..$23D7) to pal 1 ($55).
    bit PPUSTATUS
    lda #$23
    sta PPUADDR
    lda #$D0
    sta PPUADDR
    lda #$55
    ldx #8
@attr:
    sta PPUDATA
    dex
    bne @attr

    SET_PTR rgb555_m0_pal
    jsr load_split_palette
    jmp ppu_on
.endproc

.proc put_4tiles
    sta PPUDATA
    sta PPUDATA
    sta PPUDATA
    sta PPUDATA
    rts
.endproc

; ----------------------------------------------------------------------------
; Mode 1: VT369 packed 4bpp sprite tiles in NTRAM (exact bank_3e recipe)
; Copies 16 solid 4bpp tiles (0..15) to $3400-$35FF, sets $2010/$201C/$201E/$2051.
; Horizontal mirroring makes $3400 alias $3000 and nametable 0, so the BG stays off
; as in the stock loader. Shows 15 bars; color 0 is transparent.
; ----------------------------------------------------------------------------
.proc gfx_mode1_4bpp_ram
    jsr clear_screen

    ; Fill $3400-$35FF with 16 packed-4bpp solid tiles (32 bytes each).
    lda #$00
    sta ptr_lo
    lda #$34
    sta ptr_hi
    lda #0
    sta tmp0                    ; color index 0..15
@tile:
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    ora tmp0                    ; byte = (c << 4) | c
    ldy #0
@fill:
    sta (ptr_lo),y
    iny
    cpy #32
    bne @fill
    lda ptr_lo
    clc
    adc #32
    sta ptr_lo
    bcc @next_t
    inc ptr_hi
@next_t:
    inc tmp0
    lda tmp0
    cmp #16
    bcc @tile

    ; Place 64 sprites as 4 stacked rows of tiles 0..15 (Y = 96, 104, 112, 120).
    ldx #0
    stx tmp0
@spr:
    lda tmp0
    and #$30
    lsr a
    clc
    adc #96
    sta OAM_BUF,x
    inx
    lda tmp0
    and #$0F
    sta OAM_BUF,x
    inx
    lda #0
    sta OAM_BUF,x
    inx
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    clc
    adc #4
    sta OAM_BUF,x
    inx
    inc tmp0
    txa
    bne @spr                    ; 64 sprites x 4 bytes wraps X to 0

    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA

    ; Apply exact bank_3e packed-4bpp register sequence.
    lda #VT_PPU_COLCOMP         ; $80
    sta VT_PPU_MODE1
    lda #VT_VID0_SPR_4BPP       ; $10
    sta VT_EXT_VID0
    lda #$00
    sta VT_EXT_VID1
    sta VT_CHR_OUTER
    sta VT_CHR_MASK             ; restore_safe_state puts back VT_CHR_32K
    lda #(VT_VID2_EXT | VT_VID2_BIT1) ; $0A
    sta VT_EXT_VID2
    lda #$01
    sta VT_SPR_TILE_SRC
    jsr load_16color_rgb555     ; needs $201E b3 = 1, or $5200 aliases $5000 (R14)

    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #MASK_SHOW_SPR          ; sprites only
    sta PPUMASK
    rts
.endproc

; ----------------------------------------------------------------------------
; Mode 2: VT369 packed 4bpp ROM tiles (bank 1 via $2020=$01, $201C=$11)
; ----------------------------------------------------------------------------
.proc gfx_mode2_4bpp_rom
    jsr clear_screen
    jsr draw_16_stripes

    ; Fill rows 22-25 with the picture: tiles 16, 17 above 18, 19.
    lda #22
    sta tmp0
@bar_row:
    ldy tmp0
    ldx #0
    jsr set_cursor
    lda tmp0
    and #$01
    asl a
    ora #16
    ldx #32
@bar_col:
    sta PPUDATA
    eor #$01
    dex
    bne @bar_col
    inc tmp0
    lda tmp0
    cmp #26
    bcc @bar_row

    lda #(VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP) ; $11
    ldx #BANK_CHR_4BPP
    jsr set_ext_bg
    jsr load_16color_rgb555
    jmp ppu_on
.endproc

; ----------------------------------------------------------------------------
; Mode 3: VT369 packed 8bpp 256-color ROM tiles (bank 2 via $2020=$02)
; The 256 palette entries together draw one F: each is an 8x4 block of the picture.
; ----------------------------------------------------------------------------
.proc gfx_mode3_8bpp_rom
    jsr clear_screen

    ; Draw tiles 0..127 as 8 rows x 16 cols in the middle of the screen.
    lda #0
    sta tmp0                    ; first tile of the row
@row:
    lda tmp0
    lsr a
    lsr a
    lsr a
    lsr a
    clc
    adc #11
    tay
    ldx #8
    jsr set_cursor
    ldx tmp0
@col:
    stx PPUDATA
    inx
    txa
    and #$0F
    bne @col
    stx tmp0
    cpx #128
    bcc @row

    lda #(VT_VID0_SPR_8BPP | VT_VID0_SPR_4BPP | VT_VID0_BG_8BPP) ; $32, as in bank_7f page 1
    ldx #BANK_CHR_8BPP
    jsr set_ext_bg
    jsr load_256color_rgb555
    jmp ppu_on
.endproc

; Fill screen rows 6-21 with 16 double-wide vertical stripes (tiles 0..15).
.proc draw_16_stripes
    lda #6
    sta tmp0
@row:
    ldy tmp0
    ldx #0
    jsr set_cursor
    ldx #0
@col:
    stx PPUDATA
    stx PPUDATA
    inx
    cpx #16
    bcc @col
    inc tmp0
    lda tmp0
    cmp #22
    bcc @row
    rts
.endproc

; Copy 16-color RGB555 swatch palette across all 8 subpalettes in $5000/$5200.
.proc load_16color_rgb555
    ldx #0
@loop:
    txa
    and #$1F
    tay
    lda rgb555_16_pal,y
    sta VT_WIN_CGRAM_BG,x
    sta VT_WIN_CGRAM_SPR,x
    inx
    bne @loop
    rts
.endproc

; Load the 256 colors of picture 5.4 into $5000-$51FF.
.proc load_256color_rgb555
    ldx #0
@loop:
    lda rgb555_256_pal,x
    sta VT_WIN_CGRAM_BG,x
    lda rgb555_256_pal+$100,x
    sta VT_WIN_CGRAM_BG+$100,x
    inx
    bne @loop
    rts
.endproc

.segment "TEST_RODATA"
; Mode 0 RGB555 palette (4 subpalettes x 4 colors x 2 bytes; load_split_palette)
rgb555_m0_pal:
    ; Pal 0: dark blue backdrop, black, white, yellow
    .word $0006, $0000, $7FFF, $7FE0
    ; Pal 1: backdrop, pure $001F, pure $03E0, pure $7C00
    .word $0006, $001F, $03E0, $7C00
    ; Pal 2 & 3: extra ramps
    .word $0006, $001F, $03FF, $7C1F
    .word $0006, $03E0, $7FE0, $7FFF

; 16 colors that mirror around entry 8, so a wrong one breaks the symmetry
rgb555_16_pal:
    .word $0000, $7FE0, $7C00, $03FF ; 0: black  1: yellow  2: red    3: cyan
    .word $7C1F, $03E0, $001F, $7E00 ; 4: magenta 5: green  6: blue   7: orange
    .word $7FFF, $7E00, $001F, $03E0 ; 8: white, then 7 to 1 again
    .word $7C1F, $03FF, $7C00, $7FE0

; Entry i colors column (i / 2) % 16 and line (i / 32) * 2 + i % 2 of the picture:
; black letter, white frame, and a box that fades from red to yellow.
rgb555_256_pal:
.repeat 256, i
    color .set .strat(PICTURE, 16 * ((i / 32) * 2 + i .mod 2) + (i / 2) .mod 16) & $0F
    .if color = PIC_LETTER
        .word $0000
    .elseif color = PIC_FRAME
        .word $7FFF
    .else
        .word $7C00 | ((i / 32) * 4 + 1) << 5
    .endif
.endrepeat

str_g0_title: .asciiz "5.1 RGB555 COLORS"
str_g_rule:   .asciiz "----------------------------"
str_g0_cols:  .asciiz "001F    03E0    7C00"

gfx_cards:      .addr card_g0, card_g1, card_g2, card_g3
card_g0:
    .byte "5.1 RGB555 COLORS", CARD_NL, CARD_NL
    .byte "3 SQUARES, LEFT TO RIGHT:", CARD_NL
    .byte " BLUE, GREEN, RED", CARD_NL, CARD_NL
    .byte "THE TEXT MAY CHANGE COLOR.", 0
card_g1:
    .byte "5.2 4BPP SPRITES IN RAM", CARD_NL
    .byte CARD_NL
    .byte "15 SEPARATE BARS ON BLACK.", CARD_NL
    .byte "THE MIDDLE BAR IS WHITE.", CARD_NL
    .byte "BOTH SIDES MIRROR EACH", CARD_NL
    .byte "OTHER. CENTER TO EDGE:", CARD_NL
    .byte " ORANGE, BLUE, GREEN,", CARD_NL
    .byte " MAGENTA, CYAN, RED,", CARD_NL
    .byte " YELLOW", 0
card_g2:
    .byte "5.3 4BPP BACKGROUND", CARD_NL
    .byte CARD_NL
    .byte "THE COLORS OF 5.2, AS WIDE", CARD_NL
    .byte "STRIPES THAT TOUCH.", CARD_NL
    .byte "BOTH SIDES OF THE WHITE ONE", CARD_NL
    .byte "MIRROR EACH OTHER.", CARD_NL
    .byte CARD_NL
    .byte "BELOW THEM: 2 ROWS OF BLUE F", CARD_NL
    .byte "ON YELLOW, IN WHITE FRAMES", 0
card_g3:
    .byte "5.4 8BPP BACKGROUND", CARD_NL
    .byte CARD_NL
    .byte "WHITE SCREEN.", CARD_NL
    .byte "IN THE MIDDLE: A WIDE BLACK", CARD_NL
    .byte "LETTER F ON A BOX THAT FADES", CARD_NL
    .byte "FROM RED TO YELLOW", 0
