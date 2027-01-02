; Draws a picture from a 16-byte record: registers, tiles, BG block, colors and sprites.

.include "tester.inc"

; Record fields. The first ones go to the registers in scene_regs.
REG_COUNT    = 7
SC_VID0      = 0
SC_VID1      = 3
SC_MODE1     = 4
SC_VID2      = 5
SC_BANK_MODE = 7                ; VT_BANK_MODE
SC_SOURCE    = 8                ; page of CHR_SPR, seen at $8000, to copy, or 0
SC_TARGET    = 9                ; page for it in VT_WIN_NTRAM or VT_WRAM
SC_TILE      = 10               ; added to every tile number
SC_BLOCK     = 11               ; BG tile of the block behind the sprites, or 0
SC_BACKDROP  = 12               ; RGB555
SC_SPRITES   = 14               ; list of Y, tile, attributes, X; ends with LIST_END

PAL4_COLOR8  = VT_WIN_CGRAM_SPR + 2 * (4 * 16 + 8)

.segment "ZEROPAGE"
scene:          .res 2

.segment "TEST_CODE"

; Show scene A (0-15) of the table at X (low), Y (high).
.proc show_scene
    jsr set_scene
    ; fall through
.endproc

; Turn on the picture, with the BG of nametable 2.
.proc scene_on
    lda #CTRL_NT_2800
    ; fall through
.endproc

; Turn on the picture with PPUCTRL = A.
.proc scene_on_ctrl
    pha
    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    pla
    sta PPUCTRL
    ldx #(MASK_BG | MASK_SPR)
    ldy #SC_VID0
    lda (scene),y
    cmp #VT_VID0_SPR_4BPP
    bne @show
    ldx #MASK_SPR               ; no BG depth: the stock loader keeps the BG off too
@show:
    stx PPUMASK
    rts
.endproc

; Load a scene, chosen as for show_scene, but leave the screen off.
.proc set_scene
    stx scene
    sty scene+1
    asl a
    asl a
    asl a
    asl a
    adc scene                   ; carry is clear
    sta scene
    bcc @same_page
    inc scene+1
@same_page:
    jsr restore_safe_state
    lda #$28                    ; the tiles at $3400 overwrite nametable 0
    jsr clear_nametable
    jsr draw_block
    jsr copy_tiles
    lda #0
    sta VT_CHR_BANK2            ; sprite base without VT_VID2_TILEBASE
    ldy #SC_BANK_MODE
    lda (scene),y
    sta VT_BANK_MODE

    ldy #0
@reg:
    ldx scene_regs,y
    lda (scene),y
    sta PPU_REGS,x
    iny
    cpy #REG_COUNT
    bne @reg
    jsr load_colors
    jsr build_oam
    jmp send_oam
.endproc

; Fill columns 4-13 of rows 8-20 in nametable 2 with tile SC_BLOCK.
.proc draw_block
    lda #(NT2_ROW + 8)
    sta tmp0
@row:
    ldy tmp0
    ldx #4
    jsr set_cursor
    ldy #SC_BLOCK
    lda (scene),y
    ldx #10
@tile:
    sta PPUDATA
    dex
    bne @tile
    inc tmp0
    lda tmp0
    cmp #(NT2_ROW + 21)
    bne @row
    rts
.endproc

; Copy a page of tiles to RAM. The page before it becomes blank, as the BG tiles are
; there in CHR-RAM.
.proc copy_tiles
    ldy #SC_SOURCE
    lda (scene),y
    beq @done
    sta ptr_hi
    iny
    lda (scene),y
    sta cur_hi
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    lda #6                      ; $8000 slot
    sta MMC3_BANK_SEL
    lda #BANK_CHR_SPR
    sta MMC3_BANK_DATA
    ldy #0
    sty ptr_lo
    sty cur_lo
@copy:
    lda (ptr_lo),y
    sta (cur_lo),y
    iny
    bne @copy
    dec cur_hi
    tya
@clear:
    sta (cur_lo),y
    iny
    bne @clear
    lda #BANK_PRG0
    sta MMC3_BANK_DATA
@done:
    rts
.endproc

.proc load_colors
    ldy #SC_VID2
    lda (scene),y
    and #VT_VID2_EXT
    bne @linear
    SET_PTR split_colors
    jsr load_split_palette      ; changes VT_PPU_MODE1
    ldy #SC_MODE1
    lda (scene),y
    sta VT_PPU_MODE1
    rts
@linear:
    jsr load_16color_rgb555
    ldx #$7F
@sprites:                       ; 4 copies of the 4 palettes
    lda sprite_colors,x
    sta VT_WIN_CGRAM_SPR,x
    sta VT_WIN_CGRAM_SPR+$080,x
    sta VT_WIN_CGRAM_SPR+$100,x
    sta VT_WIN_CGRAM_SPR+$180,x
    dex
    bpl @sprites
    lda #<$7C00                 ; palette 4 is red
    sta PAL4_COLOR8
    lda #>$7C00
    sta PAL4_COLOR8+1
    lda #0                      ; the block is black
    sta VT_WIN_CGRAM_BG+2
    sta VT_WIN_CGRAM_BG+3
    ldy #SC_BACKDROP
    lda (scene),y
    sta VT_WIN_CGRAM_BG
    iny
    lda (scene),y
    sta VT_WIN_CGRAM_BG+1
    rts
.endproc

; Build NES or 128-sprite planar OAM in OAM_BUF, depending on VT_VID1_SPR_128.
.proc build_oam
    jsr hide_sprites
    ldy #SC_SPRITES
    lda (scene),y
    sta ptr_lo
    iny
    lda (scene),y
    sta ptr_hi
    jsr is_planar
    sta tmp1
    ldx #0                      ; sprite number, or its offset in NES OAM
@sprite:
    ldy #SC_TILE
    lda (scene),y
    ldy #1
    clc
    adc (ptr_lo),y
    sta tmp0                    ; tile
    dey
    lda (ptr_lo),y
    cmp #LIST_END
    beq @done
    ldy tmp1
    bne @planar
    sta OAM_BUF+OAM_Y,x
    lda tmp0
    sta OAM_BUF+OAM_TILE,x
    ldy #2
    lda (ptr_lo),y
    sta OAM_BUF+OAM_ATTR,x
    iny
    lda (ptr_lo),y
    sta OAM_BUF+OAM_X,x
    inx
    inx
    inx
    bne @next
@planar:
    sta OAM_BUF,x
    lda tmp0
    sta OAM_BUF+$080,x
    ldy #2
    lda (ptr_lo),y
    sta OAM_BUF+$100,x
    iny
    lda (ptr_lo),y
    sta OAM_BUF+$180,x
@next:
    inx
    lda ptr_lo
    clc
    adc #4
    sta ptr_lo
    bcc @sprite
    inc ptr_hi
    bne @sprite
@done:
    rts
.endproc

; Hide all sprites of OAM_BUF, in both formats.
.proc hide_sprites
    ldx #0
@loop:
    lda #$F8
    sta OAM_BUF,x
    lda #0
    sta OAM_BUF+$100,x
    inx
    bne @loop
    rts
.endproc

; A = 1 and Z clear if the scene uses 128-sprite OAM
.proc is_planar
    ldy #SC_VID1
    lda (scene),y
    and #VT_VID1_SPR_128
    rts
.endproc

.proc send_oam
    lda #0
    sta VT_SPR_HIGH
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
    jsr is_planar
    beq @done
    sta VT_SPR_HIGH             ; A = 1
    lda #0
    sta OAMADDR
    lda #(>OAM_BUF + 1)
    sta OAMDMA
    lda #0
    sta VT_SPR_HIGH
@done:
    rts
.endproc

.segment "TEST_RODATA"
scene_regs:     .lobytes VT_EXT_VID0, VT_TILE_BASE0, VT_TILE_BASE2, VT_EXT_VID1
                .lobytes VT_PPU_MODE1, VT_EXT_VID2, VT_SPR_TILE_SRC

; 2bpp scenes: color 1 is black in BG and sprite palette 0, and red in palette 1
split_colors:
    .word LIGHT_BLUE, $0000, $7FFF, $7FE0
    .word LIGHT_BLUE, $7C00, $03E0, $7FFF
    .word LIGHT_BLUE, $001F, $03FF, $7FFF
    .word LIGHT_BLUE, $7C1F, $7FE0, $7FFF

; 4 palettes of 16: blue, red and white for colors 1-3, one color for the bright part
; of the stairs, and black
.macro SPR_PALETTE color
    .word $0000, $001F, $7C00, $7FFF
    .res 2 * (STAIR_LIGHT - 4), $00
    .word color
    .res 2 * (15 - STAIR_LIGHT), $00
.endmacro
sprite_colors:
    SPR_PALETTE $7FFF           ; white
    SPR_PALETTE $7FE0           ; yellow
    SPR_PALETTE $03FF           ; cyan
    SPR_PALETTE $03E0           ; green
