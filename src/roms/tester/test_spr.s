; Test 6: VT369 extended sprites ($2008, $201E b2, $201D, $2022, $4201)
; and legacy VT03 4bpp/16px sprites ($2010).
; Guided steps (steps.s): the cards say what each step must show.

.include "tester.inc"

.segment "TEST_CODE"

.proc run_test_spr
    RUN_STEPS CARD_SPR, 6, apply_spr_step, 0
    sta test_status+1
    rts
.endproc

; Render step A: 0 = mode 0, 1-4 = mode 1 with aux_flag 0-3, 5 = mode 2.
; aux_flag bit 0: 0 = 16x16 4bpp, 1 = 8x16 8bpp; bit 1: 0 = $2008+$4014, 1 = $4201.
.proc apply_spr_step
    tax
    lda spr_step_mode,x
    sta sub_mode
    dex
    stx aux_flag                ; used by mode 1 only
    jmp apply_spr_mode
.endproc

.proc apply_spr_mode
    jsr restore_safe_state
    lda sub_mode
    beq @m0
    cmp #1
    beq @m1
    jmp spr_mode2_vt03
@m0:
    jmp spr_mode0_2c02_rgb555
@m1:
    jmp spr_mode1_vt369_new
.endproc

; ----------------------------------------------------------------------------
; Mode 0: Standard 2C02 64-sprite OAM + split COLCOMP palette ($3F00/$3F80)
; ----------------------------------------------------------------------------
.proc spr_mode0_2c02_rgb555
    jsr clear_screen
    PRINT_STR 2, 2, str_s0_title
    PRINT_STR 3, 2, str_s_rule

    ; Place 16 standard 8x8 sprites in 2 rows (Y=64, 80) using TILE_FRAME.
    ldx #0
    lda #0
    sta tmp0
@spr:
    lda tmp0
    and #$08
    beq @r0
    lda #80
    jmp @sy
@r0:
    lda #64
@sy:
    sta OAM_BUF,x
    inx
    lda #TILE_FRAME
    sta OAM_BUF,x
    inx
    lda tmp0
    and #$03
    sta OAM_BUF,x
    inx
    lda tmp0
    and #$07
    asl a
    asl a
    asl a
    asl a
    clc
    adc #40
    sta OAM_BUF,x
    inx
    inc tmp0
    lda tmp0
    cmp #16
    bcc @spr

    SET_PTR spr_rgb555_pal
    jsr load_split_palette      ; also sets $2010 = $80
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA

    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #(MASK_BG | MASK_SPR)
    sta PPUMASK
    rts
.endproc

; ----------------------------------------------------------------------------
; Mode 1: VT369 128-sprite 512-byte planar OAM ($201E=$0F, $201D, $2022=$07)
; Places 80 sprites (5 rows x 16 cols -> rows 0-3 = #0..63, row 4 = #64..79!)
; Backdrop color encodes aux_flag: 0=blue(4bpp+$2008), 1=purple(8bpp+$2008),
; 2=green(4bpp+$4201), 3=teal(8bpp+$4201).
; ----------------------------------------------------------------------------
.proc spr_mode1_vt369_new
    jsr clear_screen

    ; Set the extended registers first: the palette layout and the $2008 OAM page
    ; both depend on them (R1, R14).
    lda #(VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP) ; $11
    ldx #BANK_CHR_4BPP          ; BG bank (tile 0 = transparent solid 0)
    jsr set_ext_bg
    lda #BANK_CHR_SPR
    sta VT_TILE_BASE2
    lda #$00
    sta VT_TILE_BASE3
    lda aux_flag
    and #$01
    bne @fmt_8bpp
    lda #(VT_VID1_SPR_H16 | VT_VID1_SPR_W16 | VT_VID1_SPR_128) ; $07: 16x16 4bpp
    jmp @wr_1d
@fmt_8bpp:
    lda #(VT_VID1_SPR_H16 | VT_VID1_SPR_128) ; $05: 8x16 8bpp
@wr_1d:
    sta VT_EXT_VID1
    lda #(VT_VID2_EXT | VT_VID2_NEW_SPR | VT_VID2_BIT1 | VT_VID2_TILEBASE) ; $0F
    sta VT_EXT_VID2
    jsr load_spr_256_rgb555

    ; Color-code BG backdrop ($5000 entry 0) by aux_flag (0..3).
    lda aux_flag
    and #$03
    asl a
    tax
    lda m1_bg_colors,x
    sta VT_WIN_CGRAM
    lda m1_bg_colors+1,x
    sta VT_WIN_CGRAM+1

    ; Build 512-byte planar OAM in OAM_BUF ($0200-$03FF):
    ; +$000: Y, +$080: tile, +$100: attr/pal, +$180: X
    ; First hide all 128 sprites (Y = $F8).
    ldx #0
@hide:
    lda #$F8
    sta OAM_BUF+$000,x
    lda #0
    sta OAM_BUF+$080,x
    sta OAM_BUF+$100,x
    sta OAM_BUF+$180,x
    inx
    cpx #128
    bne @hide

    ; Populate 80 sprites (5 rows x 16 cols -> sprites 0..79).
    lda #0
    sta tmp0                    ; sprite index 0..79
    sta tmp1                    ; row 0..4
    lda #40
    sta tmp2                    ; Y coordinate
@row_loop:
    ldy #0                      ; col 0..15
    lda #8
    sta tmp3                    ; X coordinate
@col_loop:
    ldx tmp0
    lda tmp2
    sta OAM_BUF+$000,x          ; Y
    lda aux_flag
    and #$01                    ; tile 0 for 16x16 4bpp, tile 1 for 8x16 8bpp
    sta OAM_BUF+$080,x          ; tile
    lda tmp1
    and #$03
    sta OAM_BUF+$100,x          ; palette 0..3
    lda tmp3
    sta OAM_BUF+$180,x          ; X
    lda tmp3
    clc
    adc #15
    sta tmp3
    inc tmp0
    iny
    cpy #16
    bcc @col_loop
    lda tmp2
    clc
    adc #32
    sta tmp2
    inc tmp1
    lda tmp1
    cmp #5
    bcc @row_loop

    ; Upload 512-byte OAM via selected method (aux_flag bit 1).
    lda aux_flag
    and #$02
    bne @dma_4201

    ; Method A: $2008 high-bank select + two $4014 OAM DMAs
    lda #$00
    sta VT_SPR_HIGH
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
    lda #$01
    sta VT_SPR_HIGH
    lda #$00
    sta OAMADDR
    lda #(>OAM_BUF + 1)
    sta OAMDMA
    lda #$00
    sta VT_SPR_HIGH
    jmp @show

@dma_4201:
    ; Method B: VT369 512-byte OAM DMA trigger ($4201)
    lda #$00
    sta OAMADDR
    lda #>OAM_BUF
    sta VT_SPR_DMA_HI

@show:
    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #(MASK_BG | MASK_SPR)
    sta PPUMASK
    rts
.endproc

; ----------------------------------------------------------------------------
; Mode 2: Legacy VT03 4bpp + 16px-wide sprites ($2010 = $85, $201E = $00)
; Tile data: planar copies of TILE_FRAME at $0C00 plus filler (CHR_FONT, main.s)
; ----------------------------------------------------------------------------
.proc spr_mode2_vt03
    jsr clear_screen
    PRINT_STR 2, 2, str_s2_title
    PRINT_STR 3, 2, str_s_rule

    ldx #0
    lda #0
    sta tmp0
@spr:
    lda #96
    sta OAM_BUF,x
    inx
    lda #TILE_FRAME
    sta OAM_BUF,x
    inx
    lda tmp0
    and #$03
    sta OAM_BUF,x
    inx
    lda tmp0
    asl a
    asl a
    asl a
    asl a
    asl a
    clc
    adc #24
    sta OAM_BUF,x
    inx
    inc tmp0
    lda tmp0
    cmp #7
    bcc @spr

    SET_PTR spr_rgb555_pal
    jsr load_split_palette
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
    lda #(VT_PPU_COLCOMP | VT_PPU_SP16EN | VT_PPU_PIX16EN) ; $85
    sta VT_PPU_MODE1

    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #(MASK_BG | MASK_SPR)
    sta PPUMASK
    rts
.endproc

; Fill $5200-$53FF with 256 bright RGB555 entries for 4bpp/8bpp sprites.
.proc load_spr_256_rgb555
    lda #$00
    sta ptr_lo
    lda #$52
    sta ptr_hi
    lda #0
    sta tmp0
@loop:
    lda tmp0
    and #$0F
    asl a
    tax
    lda spr_rgb555_16,x
    ldy #0
    sta (ptr_lo),y
    lda spr_rgb555_16+1,x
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
spr_step_mode:  .byte 0, 1, 1, 1, 1, 2

m1_bg_colors:
    .word $000C                 ; 0: blue   = 16x16 4bpp + $2008/$4014
    .word $300C                 ; 1: purple = 8x16 8bpp  + $2008/$4014
    .word $0180                 ; 2: green  = 16x16 4bpp + $4201 DMA
    .word $018C                 ; 3: teal   = 8x16 8bpp  + $4201 DMA

spr_rgb555_pal:
    .word $0006, $0000, $7FFF, $7FE0
    .word $0006, $7C00, $03E0, $7FFF
    .word $0006, $001F, $03FF, $7FFF
    .word $0006, $7C1F, $7FE0, $7FFF

spr_rgb555_16:
    .word $0000, $7C00, $03E0, $001F
    .word $7FE0, $03FF, $7C1F, $7FFF
    .word $7D00, $43E0, $021F, $7E10
    .word $3C1F, $5294, $6B5A, $7FFF

str_s0_title: .asciiz "6.1 STANDARD SPRITES"
str_s2_title: .asciiz "6.6 VT03 WIDE SPRITES"
str_s_rule:   .asciiz "----------------------------"
