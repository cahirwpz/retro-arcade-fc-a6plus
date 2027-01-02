; Test 19: sprite 0 hit and sprite overflow in 2bpp and with 4bpp sprites from CHR-RAM,
; and where writes to VT_WIN_CGRAM_SPR go while VT_VID2_EXT is clear.

.include "tester.inc"

LINE_Y       = 150              ; far from the tile numbers and X positions, which a NES
                                ; takes for Y positions after the eighth sprite
LINE_SPRITES = 20               ; sprites that appear on one line, one after another
NEVER        = $FF              ; no overflow with LINE_SPRITES
BESIDE_X     = 200              ; over the backdrop, right of the block
MODE_COUNT   = 3
VID2_RAM     = VT_VID2_EXT | VT_VID2_BIT1 | VT_VID2_TILEBASE
COLOR_BG     = $11
COLOR_SPR    = $33

.segment "BSS"
; Per mode: hit over the block, hit beside it, sprites on a line that set overflow
flg_res:        .res 3 * MODE_COUNT
flg_alias:      .res 1          ; VT_WIN_CGRAM_BG after the write to VT_WIN_CGRAM_SPR
flg_mode:       .res 1
flg_stride:     .res 1          ; bytes between the Y positions of two sprites
flg_count:      .res 1
flg_next:       .res 1          ; OAM_BUF offset of the next sprite
flg_index:      .res 1          ; of this mode in flg_res

.segment "TEST_CODE"

.proc probe_flags
    lda #VT_PPU_COLCOMP
    sta VT_PPU_MODE1
    lda #VID2_RAM
    sta VT_EXT_VID2
    lda #COLOR_BG
    sta VT_WIN_CGRAM_BG
    lda #0
    sta VT_EXT_VID2
    lda #COLOR_SPR
    sta VT_WIN_CGRAM_SPR
    lda #VID2_RAM
    sta VT_EXT_VID2
    lda VT_WIN_CGRAM_BG
    sta flg_alias

    lda #0
@mode:
    sta flg_mode
    ldx #<flag_scenes
    ldy #>flag_scenes
    jsr set_scene
    jsr probe_mode
    lda flg_mode
    clc
    adc #1
    cmp #MODE_COUNT
    bne @mode
    jsr restore_safe_state
    CHECKS_STATUS flag_checks, 5
    rts
.endproc

; Measure the three results of flg_mode.
.proc probe_mode
    jsr is_planar
    bne @planar
    lda #OAM_SIZE
@planar:
    sta flg_stride              ; 1 in planar OAM

    ; Spread all sprites above the line, 4 or 8 on each, as hidden ones may count too.
    jsr is_planar
    lsr a
    ror a
    sta flg_next                ; end of the Y positions: $80 in planar OAM, or 0
    ldx #0
@spread:
    txa
    ldy flg_next
    bne @put
    lsr a
@put:
    sta OAM_BUF,x
    txa
    clc
    adc flg_stride
    tax
    cpx flg_next
    bne @spread

    lda flg_mode
    asl a
    adc flg_mode                ; carry is clear
    sta flg_index
    lda #LINE_Y
    sta OAM_BUF
    lda line_sprites+OAM_X
    jsr sprite0_hit
    ldy flg_index
    sta flg_res+0,y
    lda #BESIDE_X
    jsr sprite0_hit
    ldy flg_index
    sta flg_res+1,y

    lda #0                      ; move one more sprite to the line until the flag is set
    sta OAM_BUF
    sta flg_next
    sta flg_count
@sprite:
    jsr run_frame
    and #STATUS_OVERFLOW
    bne @store
    lda flg_count
    cmp #LINE_SPRITES
    beq @never
    ldx flg_next
    lda #LINE_Y
    sta OAM_BUF,x
    txa
    clc
    adc flg_stride
    sta flg_next
    inc flg_count
    bne @sprite
@never:
    lda #NEVER
    sta flg_count
@store:
    ldy flg_index
    lda flg_count
    sta flg_res+2,y
    rts
.endproc

; Return A = 1 if sprite 0 at X position A hits the BG, else 0.
.proc sprite0_hit
    pha
    jsr is_planar
    beq @nes
    pla
    sta OAM_BUF+$180
    jmp @run
@nes:
    pla
    sta OAM_BUF+OAM_X
@run:
    jsr run_frame
    and #STATUS_SPR0
    beq @done
    lda #1
@done:
    rts
.endproc

; Show OAM_BUF for two frames and return PPUSTATUS at the end of the second.
.proc run_frame
    jsr ppu_off
    jsr send_oam
    jsr scene_on
    jsr wait_vblank
@wait:
    lda PPUSTATUS
    bpl @wait
    rts
.endproc

.proc run_test_flags
    CHECKS_SCREEN probe_flags, str_flag_title
.endproc

; --- Data, which fits better here than in PRG_HI ---
; A block of BG tiles behind the left part of the line. Fields: scene.s
flag_scenes:
    .byte VT_VID0_NES, 0, 0, 0, VT_PPU_COLCOMP, 0, 0
    .byte 0, 0, 0, TILE_SOLID3, TILE_SOLID1
    .word 0, line_sprites
.macro RAM_FLAG_SCENE vid1, vid2
    .byte VT_VID0_SPR_4BPP | VT_VID0_BG_4BPP, BANK_CHR_4BPP, 0, vid1, $80, vid2, 0
    .byte VT_BANK_CHRRAM, TILES_SOLID, $61, 10, 5
    .word BLUE, line_sprites
.endmacro
    RAM_FLAG_SCENE 0, VID2_RAM
    RAM_FLAG_SCENE VT_VID1_SPR_128, VID2_RAM | VT_VID2_NEW_SPR
line_sprites:
    .repeat LINE_SPRITES, i
        .byte LINE_Y, 0, 0, 48 + 8 * i
    .endrepeat
    .byte LIST_END

str_flag_title: .asciiz "TEST 19: SPRITE FLAGS"
flag_checks:
    NOTE  "HIT, FALSE HIT, OVERFLOW AT:"
    CHECK " 2BPP", flg_res, {1, 0, 0}
    CHECK " 4BPP, 64 SPR", flg_res+3, {1, 0, 0}
    CHECK " 4BPP, 128 SPR", flg_res+6, {1, 0, 0}
    NOTE  "  (AT 00: FLAG ALWAYS SET)"
    NOTE  "$5200 WRITE, $201E BIT 3=0:"
    CHECK " COLOR AT $5000", flg_alias, {COLOR_BG}
    NOTE  "  (33: CHANGED  11: KEPT)"
    .byte CHECKS_END
