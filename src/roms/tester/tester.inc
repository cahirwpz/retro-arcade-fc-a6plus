; Shared equates, zero-page/RAM symbols, and cross-module declarations
; for the A6Plus VT369 interactive feature tester ROMs.

.include "memory.inc"
.include "ppu.inc"
.include "apu.inc"
.include "mmc3.inc"
.include "vt_video.inc"
.include "vt_banking.inc"
.include "vt_dma.inc"
.include "vt_alu.inc"
.include "vt_sys.inc"
.include "vt_spu.inc"
.include "console.inc"

; Fixed page-aligned RAM areas (cleared on boot in main.s)
OAM_BUF      = $0200            ; $0200-$03FF: 512-byte OAM shadow (low + high)
RAM_STUB     = $0400            ; $0400-$047F: relocatable RAM stub buffer
DMA_BUF      = $0500            ; $0500-$05FF: 256-byte DMA source buffer

; VT03 2nd APU candidate ports (unconfirmed/removed on VT369; R3)
VT_APU2_SQ1_VOL = $4020
VT_APU2_SQ1_SWP = $4021
VT_APU2_SQ1_LO  = $4022
VT_APU2_SQ1_HI  = $4023
VT_APU2_SQ2_VOL = $4024         ; overlaps VT_DMA_SRC_LO
VT_APU2_SQ2_SWP = $4025
VT_APU2_SQ2_LO  = $4026
VT_APU2_SQ2_HI  = $4027
VT_APU2_DAC     = $4030         ; DAC control of both APUs (R13)
VT_APU2_STATUS  = $4035

VT_APU2_DAC_EN  = %00001000     ; 2nd APU DAC on; off by default

; Status codes (test_status, by menu position)
STAT_NONE    = 0                ; [--] not run yet
STAT_OK      = 1                ; [OK] passed
STAT_ERR     = 2                ; [ER] failed or unsupported

; 8 KiB OneBus banks of this ROM, relative to VT_BASE (onebus.cfg)
BANK_CHR_4BPP = 1
BANK_CHR_8BPP = 2
BANK_CHR_SPR  = 3
BANK_PRG0     = 4               ; "BNK4" signature
BANK_PRG1     = 5               ; "BNK5" signature
CHR_SIG_OFFSET = $10            ; each 1 KiB of both PRG banks holds its number here

; Custom 2bpp pattern tile indices in CHR0 ($0600-$065F; 4bpp copies at $0C00)
TILE_SOLID0  = $60              ; solid color 0
TILE_SOLID1  = $61              ; solid color 1
TILE_SOLID2  = $62              ; solid color 2
TILE_SOLID3  = $63              ; solid color 3
TILE_BARS    = $64              ; 4-color horizontal bars
TILE_FRAME   = $65              ; bordered test tile
TILE_VT03_15 = $66              ; solid color 15, planar 4bpp only

; Picture for the color tests: a framed R, because a flipped, split or scrambled R
; is easy to see, and it does not look like a verdict. Each digit is a color index;
; together they use all 4 bits. Read a pixel with
; .strat(PICTURE, 16 * line + column) & $0F.
; Strokes start on odd columns, so swapped pixel pairs cut through both edges.
.linecont +
.define PICTURE .concat( \
    "8888888888888888", \
    "8888888888888888", \
    "8811111111111188", \
    "8816666666611188", \
    "8816666666666188", \
    "8816666116666188", \
    "8816666116666188", \
    "8816666666666188", \
    "8816666666611188", \
    "8816666666611188", \
    "8816666116666188", \
    "8816666116666188", \
    "8816666116666188", \
    "8811111111111188", \
    "8888888888888888", \
    "8888888888888888")
.linecont -
PIC_LETTER   = 6
PIC_FRAME    = 8

; Color index of the bright part of the sprite stairs (CHR_SPR, main.s)
STAIR_LIGHT  = 8

; Zero page (defined in main.s)
.globalzp sel_idx, nmi_tick, sub_mode, aux_flag
.globalzp cnt_lo, cnt_hi, spu_ctrl_idx, spu_411e_idx
.globalzp irq_vec               ; IRQ handler; restore_safe_state resets it

; Shared BSS (defined in main.s)
.global test_status

; Main menu & state helpers (main.s)
.global restore_safe_state, load_std_palette, load_split_palette, clear_oam_buf
.global print_hex16, print_pass_fail, wait_b_or_a, irq_ignore

; Automatic tests (have both auto-run probe and interactive screen)
.global probe_mirrors, run_test_mirrors
.global probe_cpu, run_test_cpu
.global probe_alu, run_test_alu
.global probe_dma, run_test_dma
.global probe_banks, run_test_banks
.global probe_dmalen, run_test_dmalen
.global probe_dmadst, run_test_dmadst
.global probe_irq, run_test_irq

; Pseudo-random RAM pattern (test_banks.s, prng.s)
.global fill_pattern, check_pattern, seed_pattern, prng

; Shared DMA helpers (dma.s)
.global set_ppu_addr, start_dma, stop_dma

; Result pages (checks.s)
.global checks_status, draw_checks, chk_title, chk_table

; Pictures (scene.s, test_spr.s)
.global show_scene, set_scene, scene_on, scene_on_ctrl, over_block, no_sprites
.global build_oam, hide_sprites, send_oam, is_planar
.global draw_bars               ; test_bg.s
LIST_END     = $FF              ; end of a sprite list
LIGHT_BLUE   = $0014            ; backdrop that a black BG stands out from
BLUE         = $000C
NT2_ROW      = 64               ; row of PPU $2800 for set_cursor
SIZE_16X16   = VT_VID1_SPR_H16 | VT_VID1_SPR_W16
; Pages of CHR_SPR (main.s) at $8000
TILES_STAIRS = $80
TILES_LETTER = $82
TILES_SOLID  = $83

; Load scene A of SCENES, then jump to its routine in VECTORS (address - 1), which
; completes the picture and turns the screen on.
.macro SHOW_DRAWN scenes, vectors
    pha
    ldx #<scenes
    ldy #>scenes
    jsr set_scene
    pla
    asl a
    tax
    lda vectors+1,x
    pha
    lda vectors,x
    pha
    rts
.endmacro

; Run COUNT steps with the cards of table CARDS and the scenes from SCENES on. STATUS is
; the menu position; for KNOWN_NO see RUN_STEPS.
.macro SCENE_TEST cards, scenes, count, known_no, status
    .local show
    RUN_STEPS cards, count, show, 0, known_no
    sta test_status + status
    rts
show:
    ldx #<scenes
    ldy #>scenes
    jmp show_scene
.endmacro
.global load_16color_rgb555     ; test_gfx.s

; Guided steps (steps.s). Card text has at most 28 characters a line and 16 lines.
; Its first line is the title, with at most 24.
CARD_NL      = $0A              ; next line
; Answers in step_results; 0 = none
STEP_YES     = 1
STEP_NO      = 2
.global run_steps, step_cards, step_count, step_sound, step_known, step_show

; Guided tests 5-7, 16-18 and 20-22, and interactive tests 8-10
.global run_test_gfx
.global run_test_spr
.global run_test_ramspr
.global run_test_sprfeat
.global run_test_prio
.global run_test_flags
.global run_test_bg
.global run_test_vid2
.global run_test_sprdma
.global run_test_audio
.global run_test_spu
.global run_test_spu_math
.global run_test_pad

; Probes that may freeze the console
.global run_test_freeze

; Run COUNT steps with the cards of table CARDS. SHOW gets the step number (0-based) in
; A. SOUND = 1 plays over the card instead of replacing it. Bit n of KNOWN_NO is set if
; the A6Plus does not match card n. Returns a status in A.
.macro RUN_STEPS cards, count, show, sound, known_no
    lda #<cards
    sta step_cards
    lda #>cards
    sta step_cards+1
    lda #known_no
    sta step_known
    lda #count
    sta step_count
    lda #sound
    sta step_sound
    lda #<(show - 1)
    sta step_show
    lda #>(show - 1)
    sta step_show+1
    jsr run_steps
.endmacro

.macro PRINT_HEX4_AT row, col, label, buf
    PRINT_STR row, col, label
    SET_PTR buf
    jsr print_4raw
.endmacro

; Copy code to RAM_STUB, for probes that switch the flash away.
.macro COPY_STUB first, last
    .local copy
    ldx #0
copy:
    lda first,x
    sta RAM_STUB,x
    inx
    cpx #(last - first)
    bne copy
.endmacro

; Rows of a result table, which ends with .byte CHECKS_END. CHECK compares, SHOW only
; prints, and NOTE is a line of text. Labels have up to 16 characters. One index
; serves the result and the expected bytes, as the address is ROW_EXPECTED too low.
CHECKS_END   = $FF
ROW_END      = 0                ; ROW_EXPECTED + number of result bytes (0-4)
ROW_COMPARE  = 1                ; nonzero in CHECK rows
ROW_RESULT   = 2                ; result address - ROW_EXPECTED
ROW_EXPECTED = 4                ; 4 bytes
ROW_LABEL    = 8                ; ends with a 0 byte

.macro CHECK label, result, expected
    .local first, last
    .byte ROW_EXPECTED + last - first, 1
    .addr result - ROW_EXPECTED
first:
    .byte expected
last:
    .res 4 - (last - first)
    .asciiz label
.endmacro

.macro SHOW label, result, count
    .byte ROW_EXPECTED + count, 0
    .addr result - ROW_EXPECTED
    .res 4
    .asciiz label
.endmacro

.macro NOTE text
    .byte ROW_EXPECTED, 0
    .res 6
    .asciiz text
.endmacro

; Compare a table and store the badge at menu position INDEX.
.macro CHECKS_STATUS table, index
    lda #<table
    sta chk_table
    lda #>table
    sta chk_table+1
    jsr checks_status
    sta test_status + index
.endmacro

; Body of an automatic test: run PROBE, which ends with CHECKS_STATUS, and draw the
; table. A runs it again.
.macro CHECKS_SCREEN probe, title
    .local rerun
rerun:
    jsr ppu_off
    jsr probe
    lda #<title
    sta chk_title
    lda #>title
    sta chk_title+1
    jsr draw_checks
    jsr wait_b_or_a
    bne rerun
    rts
.endmacro
