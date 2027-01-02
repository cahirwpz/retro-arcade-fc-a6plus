; Shared code of the four A6Plus VT369 tester ROMs: cpu, video, spu and hw.
; Boots in safe 2C02 NES mode; joypad selects tests.
;
; One NES 2.0 header serves both targets. NintendulatorNRS needs mapper 256 and the
; VT369 console type (R14). The stock loader reads only bytes 4-6 (docs/boards/a6plus/sd-card.md):
; 4 x 16 KiB PRG gives $410B = $03, and no CHR gives $201A = $40, tiles from bank 0.

.include "tester.inc"

MENU_ROW0 = 5                   ; first menu row; entries use every second row

; ----------------------------------------------------------------------------
; Menu of each ROM; the Makefile defines one ROM_* symbol and links its tests.
; Tests with a status badge come first, and test_status uses the menu position.
; Test numbers are unique across the ROMs; never reuse one, as hwref/sources.toml
; cites them.
; ----------------------------------------------------------------------------
.segment "RODATA"

.ifdef ROM_cpu
TEST_COUNT  = 9
BADGE_COUNT = 8
str_title:     .asciiz "A6PLUS VT369 CPU TESTER"
test_vec:      .word run_test_mirrors - 1, run_test_cpu - 1, run_test_alu - 1, run_test_dma - 1
               .word run_test_banks - 1, run_test_dmalen - 1, run_test_dmadst - 1, run_test_irq - 1
               .word run_test_freeze - 1
menu_lbl:      .word str_m0, str_m1, str_m2, str_m3, str_m4, str_m5, str_m6, str_m7, str_m8
str_m0:        .asciiz "1.MIRRORS $3000/$5000"
str_m1:        .asciiz "2.CPU 5M/$6000/$4119"
str_m2:        .asciiz "3.HW ALU $4130-$4137"
str_m3:        .asciiz "4.EXT DMA $4024/$4034"
str_m4:        .asciiz "11.RAM + CHR BANKS"
str_m5:        .asciiz "12.DMA LENGTHS"
str_m6:        .asciiz "13.DMA COLORS/$412D"
str_m7:        .asciiz "14.SCANLINE IRQ"
str_m8:        .asciiz "15.MAY FREEZE: PROBES"
.endif

.ifdef ROM_video
TEST_COUNT  = 9
BADGE_COUNT = 9
str_title:     .asciiz "A6PLUS VT369 VIDEO TESTER"
test_vec:      .word run_test_gfx - 1, run_test_spr - 1, run_test_ramspr - 1
               .word run_test_sprfeat - 1, run_test_prio - 1, run_test_flags - 1
               .word run_test_bg - 1, run_test_vid2 - 1, run_test_sprdma - 1
menu_lbl:      .word str_m0, str_m1, str_m2, str_m3, str_m4, str_m5, str_m6, str_m7, str_m8
str_m0:        .asciiz "5.GFX RGB555/4B/8BPP"
str_m1:        .asciiz "6.EXT SPR $2008/$201E"
str_m2:        .asciiz "16.ROM/RAM SPRITES"
str_m3:        .asciiz "17.NTRAM SPRITES"
str_m4:        .asciiz "18.SPRITE PRIORITY"
str_m5:        .asciiz "19.SPRITE FLAGS"
str_m6:        .asciiz "20.BACKGROUNDS"
str_m7:        .asciiz "21.$201E BITS 1 AND 4"
str_m8:        .asciiz "22.SPRITE/COLOR DMA"
.endif

.ifdef ROM_spu
TEST_COUNT  = 3
BADGE_COUNT = 1
str_title:     .asciiz "A6PLUS VT369 SPU TESTER"
test_vec:      .word run_test_audio - 1, run_test_spu - 1, run_test_spu_math - 1
menu_lbl:      .word str_m0, str_m1, str_m2
str_m0:        .asciiz "7.AUDIO APU1 VS APU2"
str_m1:        .asciiz "8.SPU BOOT/RAM/DAC"
str_m2:        .asciiz "9.SPU MATH/CLOCK"
.endif

.ifdef ROM_hw
TEST_COUNT  = 1
BADGE_COUNT = 0
str_title:     .asciiz "A6PLUS VT369 HW TESTER"
test_vec:      .word run_test_pad - 1
menu_lbl:      .word str_m0
str_m0:        .asciiz "10.BUTTON CHECK"
.endif

.segment "HEADER"
.byte $4E, $45, $53, $1A
.byte 4, 0                      ; 4 x 16 KiB PRG; OneBus CHR comes from PRG
.byte $00, $0B                  ; NES 2.0, extended console type in byte 13
.byte $01, $00                  ; mapper 256, submapper 0
.byte $07, $00                  ; 8 KiB WRAM, no CHR-RAM
.byte $00, $0A, $00, $00        ; NTSC, console type VT369

; Bank signatures in banks 4 and 5 ($8000, $A000) for the $4112 and SPU extdata
; probes. They must differ within the first 4 bytes, which is all the probes read.
; Every 1 KiB has its number at CHR_SIG_OFFSET, for the CHR bank probe.
.macro BANK_SIGNATURES name, bank
    .repeat 8, kib
        .byte name
        .res CHR_SIG_OFFSET - 4, $FF
        .byte 8 * bank + kib
        .res $400 - CHR_SIG_OFFSET - 1, $FF
    .endrepeat
.endmacro

.segment "PRG0_SIG"
    BANK_SIGNATURES "BNK4", BANK_PRG0
.segment "PRG1_SIG"
    BANK_SIGNATURES "BNK5", BANK_PRG1

; ----------------------------------------------------------------------------
; Zero page
; ----------------------------------------------------------------------------
.segment "ZEROPAGE"
ptr_lo:         .res 1
ptr_hi:         .res 1
tmp0:           .res 1
tmp1:           .res 1
tmp2:           .res 1
tmp3:           .res 1
cur_lo:         .res 1
cur_hi:         .res 1
row_cur:        .res 1
col_cur:        .res 1
pad_cur:        .res 1
pad_prev:       .res 1
pad_new:        .res 1
sel_idx:        .res 1          ; selected menu entry, 0-based
nmi_tick:       .res 1          ; incremented every NMI for frame timing
sub_mode:       .res 1          ; interactive sub-mode index
aux_flag:       .res 1          ; interactive toggle flag
cnt_lo:         .res 1          ; general 16-bit counter low
cnt_hi:         .res 1          ; general 16-bit counter high
spu_ctrl_idx:   .res 1          ; SPU $4162 table index
spu_411e_idx:   .res 1          ; SPU $411E table index
irq_vec:        .res 2          ; IRQ handler

; ----------------------------------------------------------------------------
; Shared BSS ($0600-$07FF)
; ----------------------------------------------------------------------------
.segment "BSS"
test_status:    .res 9          ; STAT_NONE/OK/ERR by menu position
.assert BADGE_COUNT <= 9, error, "test_status is too small"

; ----------------------------------------------------------------------------
; Reset, NMI, and main menu loop (fixed last bank $E000-$FFF9)
; ----------------------------------------------------------------------------
.segment "CODE"

.proc reset
    sei
    cld
    ldx #$FF
    txs
    lda #(FRAME_5STEP | FRAME_IRQ_OFF)
    sta JOY2_FRAME
    lda #0
    sta PPUCTRL
    sta PPUMASK
    sta APU_DMC_FREQ
    sta APU_STATUS
    sta MMC3_IRQ_DIS

    ; Wait 2 vblanks for PPU warmup.
    bit PPUSTATUS
@wait1:
    bit PPUSTATUS
    bpl @wait1
@wait2:
    bit PPUSTATUS
    bpl @wait2

    ; Clear zero page ($00-$FF) and RAM ($0200-$07FF).
    lda #0
    tax
@clr:
    sta $00,x
    sta $0200,x
    sta $0300,x
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    inx
    bne @clr
    jsr reset_irq_vec

    ; Configure standard MMC3 banks (PRG mode 0: $C000=-2 fixed, $E000=-1 fixed).
    ldx #0
@banks:
    stx MMC3_BANK_SEL
    lda banks_init,x
    sta MMC3_BANK_DATA
    inx
    cpx #8
    bne @banks
    lda #MMC3_MIRROR_H
    sta MMC3_MIRROR

    jsr clear_oam_buf
    jsr load_std_palette
    jsr draw_menu
    jsr read_pad                ; absorb buttons held from console launcher

menu_loop:
    jsr wait_vblank
    jsr read_pad

    lda pad_new
    and #BUTTON_UP
    beq @chk_dn
    dec sel_idx
    bpl @redraw_cursor
    lda #(TEST_COUNT - 1)
    sta sel_idx
    jmp @redraw_cursor

@chk_dn:
    lda pad_new
    and #BUTTON_DOWN
    beq @chk_start
    inc sel_idx
    lda sel_idx
    cmp #TEST_COUNT
    bcc @redraw_cursor
    lda #0
    sta sel_idx

@redraw_cursor:
    jsr draw_menu_cursor
    jmp menu_loop

@chk_start:
    lda pad_new
    and #BUTTON_START
    beq @chk_a
    jsr run_auto_suite
    jsr restore_safe_state
    jsr draw_menu
    jsr read_pad
    jmp menu_loop

@chk_a:
    lda pad_new
    and #BUTTON_A
    beq menu_loop
    jsr dispatch_test
    jsr restore_safe_state
    jsr draw_menu
    jsr read_pad
    jmp menu_loop
.endproc

.proc nmi_handler
    inc nmi_tick
    rti
.endproc

.proc irq_handler
    jmp (irq_vec)
.endproc

.proc irq_ignore
    rti
.endproc

.proc reset_irq_vec
    lda #<irq_ignore
    sta irq_vec
    lda #>irq_ignore
    sta irq_vec+1
    rts
.endproc

; ----------------------------------------------------------------------------
; Menu dispatch and safe auto-run (tests 1-4 and 11-14, cpu ROM only)
; ----------------------------------------------------------------------------
.proc run_auto_suite
.ifdef ROM_cpu
    jsr ppu_off
    jsr probe_mirrors
    jsr probe_cpu
    jsr probe_alu
    jsr probe_dma
    jsr probe_banks
    jsr probe_dmalen
    jsr probe_dmadst
    jsr probe_irq
.endif
    rts
.endproc

.proc dispatch_test
    lda sel_idx
    asl a
    tax
    lda test_vec+1,x
    pha
    lda test_vec,x
    pha
    rts
.endproc

; ----------------------------------------------------------------------------
; Safe state restoration (called on exit from every test)
; ----------------------------------------------------------------------------
.proc restore_safe_state
    jsr ppu_off
    sei
    jsr reset_irq_vec
    lda #0
    sta VT_IRQ_DISABLE
    sta VT_BANK_MODE            ; MMC3_BANK_SEL does not clear VT_BANK_CHRRAM (R27)
    sta VT_PPU_MODE1
    sta VT_EXT_VID1
    sta VT_EXT_VID2
    sta VT_EXT_VID3
    sta VT_TILE_BASE0
    sta VT_TILE_BASE1
    sta VT_TILE_BASE2
    sta VT_TILE_BASE3
    sta VT_SPR_TILE_SRC
    sta VT_NT_FORMAT
    sta VT_CHR_OUTER
    sta VT_SPR_HIGH
    sta VT_DMA_CTRL
    sta VT_DMA_SRC_LO
    sta VT_DMA_EXT
    sta APU_STATUS
    sta VT_APU2_STATUS
    sta VT_SPU_CTRL
    sta VT_EXT_ROM_BANK
    lda #VT_CHR_32K             ; 32 KiB CHR window at bank 0
    sta VT_CHR_MASK
    lda #VT_VID0_NES
    sta VT_EXT_VID0
    lda #VT_CPU_NES
    sta VT_CPU_CTRL
    lda #VT_PRG_64K             ; as the stock loader sets it for this ROM size
    sta VT_PRG_CTRL

    ; Restore MMC3 CHR/PRG banks and horizontal mirroring.
    ldx #0
@banks:
    stx MMC3_BANK_SEL
    lda banks_init,x
    sta MMC3_BANK_DATA
    inx
    cpx #8
    bne @banks
    lda #MMC3_MIRROR_H
    sta MMC3_MIRROR

    jsr clear_oam_buf
    lda #0
    sta OAMADDR
    lda #>OAM_BUF
    sta OAMDMA
    jsr load_std_palette
    rts
.endproc

.proc load_std_palette
    bit PPUSTATUS
    lda #>PALETTE_BG
    sta PPUADDR
    lda #<PALETTE_BG
    sta PPUADDR
    ldx #0
@loop:
    lda std_palette,x
    sta PPUDATA
    inx
    cpx #32
    bne @loop
    rts
.endproc

; Enable $2010 COLCOMP and load 16 RGB555 words from ptr_lo/ptr_hi, repeated over
; all 128 entries. Outside extended mode ($201E b3 = 0) the palette is split: low
; bytes at PPU $3F00-$3F7F, high bytes at $3F80-$3FFF (R1, R14).
.proc load_split_palette
    lda #VT_PPU_COLCOMP
    sta VT_PPU_MODE1
    bit PPUSTATUS
    lda #>PALETTE_BG
    sta PPUADDR
    lda #<PALETTE_BG
    sta PPUADDR
    sta tmp0                    ; 0 = low bytes, 1 = high bytes
@half:
    ldx #0
@loop:
    txa
    and #$0F
    asl a
    ora tmp0
    tay
    lda (ptr_lo),y
    sta PPUDATA
    inx
    bpl @loop                   ; 128 entries
    inc tmp0
    lda tmp0
    cmp #2
    bcc @half
    rts
.endproc

.proc clear_oam_buf
    lda #OAM_HIDE
    ldx #0
@loop:
    sta OAM_BUF,x
    sta OAM_BUF+$100,x
    inx
    bne @loop
    rts
.endproc

; ----------------------------------------------------------------------------
; Main menu rendering
; ----------------------------------------------------------------------------
.proc draw_menu
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_title
    PRINT_STR 3, 2, str_rule

    lda #0
    sta tmp0
@row_loop:
    lda tmp0
    asl a
    clc
    adc #MENU_ROW0
    tay
    ldx #4
    jsr set_cursor
    lda tmp0
    asl a
    tax
    lda menu_lbl,x
    sta ptr_lo
    lda menu_lbl+1,x
    sta ptr_hi
    jsr puts

    ; Badge at column 26 (leaves 1-char gap after 21-char labels, 2-char right margin)
    lda tmp0
    asl a
    clc
    adc #MENU_ROW0
    tay
    ldx #26
    jsr set_cursor
    ldx tmp0
    cpx #BADGE_COUNT
    bcs @ui_badge
    lda test_status,x
    cmp #STAT_OK
    beq @ok
    cmp #STAT_ERR
    beq @err
    PUTS_ADDR str_b_none
    jmp @next
@ok:
    PUTS_ADDR str_b_ok
    jmp @next
@err:
    PUTS_ADDR str_b_err
    jmp @next
@ui_badge:
    PUTS_ADDR str_b_ui
@next:
    inc tmp0
    lda tmp0
    cmp #TEST_COUNT
    bcc @row_loop

    PRINT_STR 24, 2, str_rule
    PRINT_STR 25, 2, str_menu_keys
    PRINT_STR 26, 2, str_menu_hint
    jsr draw_menu_cursor_off
    jmp ppu_on
.endproc

; Update cursor marker in vblank without blanking the display.
.proc draw_menu_cursor
    jsr wait_vblank
    jsr draw_menu_cursor_off
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    rts
.endproc

.proc draw_menu_cursor_off
    lda #0
    sta tmp0
@loop:
    lda tmp0
    asl a
    clc
    adc #MENU_ROW0
    tay
    ldx #2
    jsr set_cursor
    lda tmp0
    cmp sel_idx
    beq @sel
    lda #' '
    jmp @put
@sel:
    lda #'>'
@put:
    jsr putc
    inc tmp0
    lda tmp0
    cmp #TEST_COUNT
    bcc @loop
    rts
.endproc

; ----------------------------------------------------------------------------
; Shared formatting & input helpers
; ----------------------------------------------------------------------------
; Print 16-bit value (A = hi, X = lo) as 4 hex digits.
.proc print_hex16
    pha
    txa
    pha
    pla
    sta tmp1
    pla
    jsr print_hex
    lda tmp1
    jmp print_hex
.endproc

; Print "PASS" if A != 0, else "FAIL".
.proc print_pass_fail
    cmp #0
    beq @fail
    PUTS_ADDR str_pass
    rts
@fail:
    PUTS_ADDR str_fail
    rts
.endproc

; Wait until B (returns A = 0) or A (returns A = 1) is newly pressed.
.proc wait_b_or_a
@loop:
    jsr wait_vblank
    jsr read_pad
    lda pad_new
    and #BUTTON_B
    beq @chk_a
    lda #0
    rts
@chk_a:
    lda pad_new
    and #BUTTON_A
    beq @loop
    lda #1
    rts
.endproc

; ----------------------------------------------------------------------------
; Tables and strings (PRG_HI RODATA)
; ----------------------------------------------------------------------------
.segment "RODATA"

banks_init:                     ; R0-R7: 1 KiB CHR banks, then 8 KiB PRG banks
    .byte 0, 2, 4, 5, 6, 7, 4, 5

std_palette:
.repeat 4
    .byte $02, $0F, $30, $11    ; BG: blue backdrop, black, white, light blue
.endrepeat
.repeat 4
    .byte $02, $16, $28, $30    ; SPR: red, yellow, white
.endrepeat

str_rule:      .asciiz "----------------------------"
str_b_none:    .asciiz "[--]"
str_b_ok:      .asciiz "[OK]"
str_b_err:     .asciiz "[ER]"
str_b_ui:      .asciiz "[UI]"
.ifdef ROM_cpu
str_menu_keys: .asciiz "UP/DN:SEL  A:OPEN  ST:AUTO"
.else
str_menu_keys: .asciiz "UP/DN:SEL  A:OPEN"
.endif
str_menu_hint: .asciiz "INSIDE TEST: B RETURNS HERE"
str_pass:      .asciiz "PASS"
str_fail:      .asciiz "FAIL"

; ----------------------------------------------------------------------------
; Vectors
; ----------------------------------------------------------------------------
.segment "VECTORS"
.word nmi_handler, reset, irq_handler

; Stairs, readable on a poor LCD by brightness alone. Lost data changes their outline.
.macro STAIRS height, step_bytes, light, dark
    .repeat height, line
    .repeat 4, step
        .if line / (height / 4) >= step
            .res step_bytes, light
        .else
            .res step_bytes, dark
        .endif
    .endrepeat
    .endrepeat
.endmacro

; ----------------------------------------------------------------------------
; CHR Bank 0 ($0000-$1FFF, OneBus bank 0): Base Seven font + 2bpp test tiles
; ----------------------------------------------------------------------------
.segment "CHR_FONT"
.incbin "base7mono8x8.chr", 0, $0600

; Tiles $60-$65 (custom 2bpp pattern tiles)
.res 16, $00                    ; $60 TILE_SOLID0 (color 0)
.res 8, $FF                     ; $61 TILE_SOLID1 (color 1)
.res 8, $00
.res 8, $00                     ; $62 TILE_SOLID2 (color 2)
.res 8, $FF
.res 8, $FF                     ; $63 TILE_SOLID3 (color 3)
.res 8, $FF
; $64 TILE_BARS (rows 0-1=c0, 2-3=c1, 4-5=c2, 6-7=c3)
.byte $00, $00, $FF, $FF, $00, $00, $FF, $FF
.byte $00, $00, $00, $00, $FF, $FF, $FF, $FF
; $65 TILE_FRAME (1px color-3 border around color-1 interior)
.byte $FF, $FF, $FF, $FF, $FF, $FF, $FF, $FF
.byte $FF, $81, $81, $81, $81, $81, $81, $FF

; Tiles $60-$65 again at their planar 4bpp addresses ($0C00 = $60 * 32; planes 2-3
; zero), for VT03 4bpp sprites and in case $2010 b7 alone doubles BG addresses (R14).
.res $0C00 - $0660, $00
.res 32, $00                    ; $60
.res 8, $FF                     ; $61
.res 24, $00
.res 8, $00                     ; $62
.res 8, $FF
.res 16, $00
.res 16, $FF                    ; $63
.res 16, $00
.byte $00, $00, $FF, $FF, $00, $00, $FF, $FF ; $64
.byte $00, $00, $00, $00, $FF, $FF, $FF, $FF
.res 16, $00
.byte $FF, $FF, $FF, $FF, $FF, $FF, $FF, $FF ; $65
.byte $FF, $81, $81, $81, $81, $81, $81, $FF
.res 16, $00
; Fill the rest with an opaque nested box, so 16-pixel-wide sprites stay visible
; whichever way the hardware scales their tile address.
.res 32, $FF                    ; $66 TILE_VT03_15
.repeat ($1F80 - $0CE0) / 8
    .byte $FF, $81, $BD, $A5, $A5, $BD, $81, $FF
.endrepeat
    STAIRS 16, 2, $88, $66      ; $1F80: 16x16 4bpp, tile 63

; ----------------------------------------------------------------------------
; CHR Bank 1 ($2000-$3FFF, OneBus bank 1): VT369 packed 4bpp BG tiles
; 16 solid tiles (0..15, 32B each) + the picture in tiles 16-19
; ----------------------------------------------------------------------------
.segment "CHR_4BPP"
.repeat 16, c
    .res 32, (c | (c << 4))
.endrepeat
.macro PIC_4BPP left, top, width, height
    .repeat height, line
    .repeat width / 2, pair
        pixel .set 16 * (top + line) + left + 2 * pair
        .byte (.strat(PICTURE, pixel) & $0F) | (.strat(PICTURE, pixel + 1) & $0F) << 4
    .endrepeat
    .endrepeat
.endmacro
    PIC_4BPP 0, 0, 8, 8
    PIC_4BPP 8, 0, 8, 8
    PIC_4BPP 0, 8, 8, 8
    PIC_4BPP 8, 8, 8, 8
    .res $1100 - $280
    .res 32, $66                ; tile $88: the first bar of test 20. The next three are
                                ; tiles $188 (bank 2), $288 (CHR_SPR) and $388 (bank 4).

; ----------------------------------------------------------------------------
; CHR Bank 2 ($4000-$5FFF, OneBus bank 2): VT369 packed 8bpp BG tiles
; 128 tiles x 64B = 8192B: tile k shows color 2*k (top) and 2*k+1 (bottom)
; ----------------------------------------------------------------------------
.segment "CHR_8BPP"
.repeat 128, t
    .res 32, (t * 2)
    .res 32, (t * 2 + 1)
.endrepeat

; ----------------------------------------------------------------------------
; CHR Bank 3 ($6000-$7FFF, OneBus bank 3): VT369 extended sprite tiles
; Stairs for the sprite tests. Each format has its own tile; test_spr.s holds the
; numbers.
; ----------------------------------------------------------------------------
.segment "CHR_SPR"
    STAIRS 8, 1, $88, $66       ; $000: 8x8 4bpp, tile 0
    .res $20
    STAIRS 8, 2, $28, $26       ; $040: 8x8 8bpp, tile 1
    STAIRS 16, 2, $88, $66      ; $080: 16x16 4bpp, tile 1
    STAIRS 16, 4, $88, $86      ; $100: 16x16 8bpp, tile 1
    PIC_4BPP 0, 0, 16, 16       ; $200: the picture as one 16x16 or two 16x8 sprites
    PIC_4BPP 0, 0, 8, 16        ; $280: its halves as 8x16 sprites
    PIC_4BPP 8, 0, 8, 16
    .res 64, $22                ; $300: solid color 2, in 4bpp and 8bpp
    .res 64, $33                ; $340: solid color 3
    .res $400 - $380
.repeat 256, pixel              ; $400: the picture as 16x16 8bpp, tile 4
    .byte .strat(PICTURE, pixel) & $0F
.endrepeat
    .res 256, PIC_LETTER        ; $500: tile 5
    .res 256, 1                 ; $600: tile 6
    .res 256, PIC_FRAME         ; $700: tile 7
    .res $1100 - $800
    .res 32, $55                ; $1100: 8x8 4bpp, tile $88
