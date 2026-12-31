; Test 5: VT369 RGB555, packed 4bpp (RAM & ROM), and packed 8bpp BG graphics.
; Controls: LEFT/RIGHT cycle modes 0..3, B returns to main menu.

.include "tester.inc"

GFX_MODE_COUNT = 4

.segment "TEST_CODE"

.proc run_test_gfx
    lda #0
    sta sub_mode
@draw:
    jsr apply_gfx_mode
@loop:
    jsr wait_vblank
    jsr read_pad
    lda pad_new
    and #BUTTON_B
    bne @exit
    lda pad_new
    and #BUTTON_RIGHT
    beq @chk_left
    inc sub_mode
    lda sub_mode
    cmp #GFX_MODE_COUNT
    bcc @draw
    lda #0
    sta sub_mode
    jmp @draw
@chk_left:
    lda pad_new
    and #BUTTON_LEFT
    beq @loop
    dec sub_mode
    bpl @draw
    lda #(GFX_MODE_COUNT - 1)
    sta sub_mode
    jmp @draw
@exit:
    rts
.endproc

; Reset extended video state and render the currently selected sub_mode (0..3).
.proc apply_gfx_mode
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

    PRINT_STR 14, 2, str_g0_note1
    PRINT_STR 15, 2, str_g0_note2
    PRINT_STR 18, 2, str_g0_m1
    PRINT_STR 19, 2, str_g0_m2
    PRINT_STR 20, 2, str_g0_m3
    PRINT_STR 23, 2, str_g_rule
    PRINT_STR 24, 2, str_g_keys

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
    jsr load_16color_rgb555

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
    sta VT_CHR_MASK             ; restore_safe_state puts back CHR_MASK_32K_32K
    lda #(VT_VID2_EXT | VT_VID2_BIT1) ; $0A
    sta VT_EXT_VID2
    lda #$01
    sta VT_SPR_TILE_SRC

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
; Mode 2: VT369 packed 4bpp ROM tiles (CHR bank 5 via $2020=$05, $201C=$11)
; ----------------------------------------------------------------------------
.proc gfx_mode2_4bpp_rom
    jsr clear_screen
    jsr draw_16_stripes

    ; Fill rows 22-25 with tile 16 (16-color horizontal bar inside one tile).
    lda #22
    sta tmp0
@bar_row:
    ldy tmp0
    ldx #0
    jsr set_cursor
    lda #16
    ldx #32
@bar_col:
    sta PPUDATA
    dex
    bne @bar_col
    inc tmp0
    lda tmp0
    cmp #26
    bcc @bar_row

    lda #(VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP) ; $11
    ldx #$05                    ; CHR_4BPP = OneBus bank 5 relative to VT_BASE
    jsr set_ext_bg
    jsr load_16color_rgb555
    jmp ppu_on
.endproc

; ----------------------------------------------------------------------------
; Mode 3: VT369 packed 8bpp 256-color ROM tiles (CHR bank 6 via $2020=$06)
; Displays all 256 RGB555 entries (128 tiles x 2 colors/tile) across screen.
; ----------------------------------------------------------------------------
.proc gfx_mode3_8bpp_rom
    jsr clear_screen

    ; Draw 128 tiles (0..127) as 8 rows x 16 cols (2 tiles wide = 32 cols,
    ; 2 rows tall = 16 rows on screen rows 6-21).
    lda #0
    sta tmp0                    ; band row 0..7
@band:
    lda tmp0
    asl a
    clc
    adc #6
    sta tmp1                    ; screen row = 6 + band*2
    jsr draw_8bpp_band_row
    inc tmp1
    jsr draw_8bpp_band_row
    inc tmp0
    lda tmp0
    cmp #8
    bcc @band

    lda #(VT_VID0_SPR_8BPP | VT_VID0_SPR_4BPP | VT_VID0_BG_8BPP) ; $32, as in bank_7f page 1
    ldx #$06                    ; CHR_8BPP = OneBus bank 6 relative to VT_BASE
    jsr set_ext_bg
    jsr load_256color_rgb555
    jmp ppu_on
.endproc

; Draw one screen row (tmp1) of 16 double-wide tiles starting at tile tmp0*16.
.proc draw_8bpp_band_row
    ldy tmp1
    ldx #0
    jsr set_cursor
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    sta tmp2                    ; tile index
    ldx #16
@col:
    lda tmp2
    sta PPUDATA
    sta PPUDATA
    inc tmp2
    dex
    bne @col
    rts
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
    sta $5000,x
    sta $5200,x
    inx
    bne @loop
    rts
.endproc

; Generate 256 distinct RGB555 colors (3-bit R, 3-bit G, 2-bit B) into $5000-$51FF.
.proc load_256color_rgb555
    lda #$00
    sta ptr_lo
    lda #$50
    sta ptr_hi
    lda #0
    sta tmp0                    ; color index 0..255
@loop:
    ; i = RRRGGGBB; green GGG expands to 5 bits as GGGGG = g2 g1 g0 g2 g1.
    ; Low byte = ((i & $04) << 5) | ((i & $18) << 2) | ((i & $03) << 3) | (i & $03)
    lda tmp0
    and #$18
    asl a
    asl a
    sta tmp1
    lda tmp0
    and #$04
    beq @blue
    lda #$80
    ora tmp1
    sta tmp1
@blue:
    lda tmp0
    and #$03
    asl a
    asl a
    asl a
    ora tmp1
    sta tmp1
    lda tmp0
    and #$03
    ora tmp1
    ldy #0
    sta (ptr_lo),y

    ; High byte = ((i & $E0) >> 1) | ((i & $18) >> 3)
    lda tmp0
    and #$E0
    lsr a
    sta tmp1
    lda tmp0
    and #$18
    lsr a
    lsr a
    lsr a
    ora tmp1
    iny
    sta (ptr_lo),y

    lda ptr_lo
    clc
    adc #2
    sta ptr_lo
    bcc @next
    inc ptr_hi
@next:
    inc tmp0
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

; 16-color RGB555 rainbow + greyscale palette (32 bytes)
rgb555_16_pal:
    .word $0000, $001F, $03E0, $7C00 ; 0:blk 1:$001F 2:$03E0 3:$7C00
    .word $03FF, $7FE0, $7C1F, $7FFF ; 4..7: mixes + white
    .word $1084, $2108, $318C, $4210 ; 8..11: dark->mid grey
    .word $5294, $6318, $739C, $7FFF ; 12..15: light grey->white

str_g0_title: .asciiz "TEST 5: GFX M0 (COLCOMP)"
str_g_rule:   .asciiz "----------------------------"
str_g0_cols:  .asciiz "001F    03E0    7C00"
str_g0_note1: .asciiz "EXPECT 001F=BLU 03E0=GRN"
str_g0_note2: .asciiz "       7C00=RED (RGB555)"
str_g0_m1:    .asciiz "RIGHT-> M1: 4BPP SPR ($3400)"
str_g0_m2:    .asciiz "        M2: 4BPP ROM ($2020)"
str_g0_m3:    .asciiz "        M3: 8BPP 256C ($201C)"
str_g_keys:   .asciiz "LEFT/RIGHT:MODE   B:MENU"
