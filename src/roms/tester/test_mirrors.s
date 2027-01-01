; Test 1: VT369 direct CPU mirrors ($3000-$3FFF NTRAM and $5000-$53FF CGRAM).

.include "tester.inc"

.segment "BSS"
mir_p2c:        .res 4          ; PPU $2800 -> CPU $3800 readback
mir_c2p:        .res 4          ; CPU $3800 -> PPU $2800 readback
mir_nt_alias:   .res 2          ; CPU $3400, $3C00 while $3800=$5A
mir_cg_5000:    .res 4          ; CPU $5000..$5003 readback
mir_cg_5200:    .res 4          ; CPU $5200..$5203 readback
mir_cg_3c00:    .res 5          ; PPU $3C00.. raw reads (byte 0 may be stale)
mir_cg_3e00:    .res 5          ; PPU $3E00.. raw reads (byte 0 may be stale)
mir_nt_ok:      .res 1
mir_cg_ok:      .res 1

; Branch to match if 4 bytes at buf equal pat_cg50 + pat_off.
.macro CG_MATCH buf, pat_off, match
    SET_PTR buf
    ldx #pat_off
    jsr cg_compare
    beq match
.endmacro

.segment "TEST_CODE"

; Return Z=1 if 4 bytes at ptr_lo/ptr_hi equal pat_cg50 + X.
.proc cg_compare
    ldy #0
@loop:
    lda (ptr_lo),y
    cmp pat_cg50,x
    bne @done
    inx
    iny
    cpy #4
    bne @loop
@done:
    rts
.endproc

.proc probe_mirrors
    ; --- 1A: PPU $2800 -> CPU $3800 ---
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    ldx #0
@w_ppu:
    lda pat_p2c,x
    sta PPUDATA
    inx
    cpx #4
    bne @w_ppu

    ldx #0
@r_cpu:
    lda VT_WIN_NTRAM+$800,x
    sta mir_p2c,x
    inx
    cpx #4
    bne @r_cpu

    ; --- 1B: CPU $3800 -> PPU $2800 + mirroring check ---
    ldx #0
@w_cpu:
    lda pat_c2p,x
    sta VT_WIN_NTRAM+$800,x
    inx
    cpx #4
    bne @w_cpu

    lda VT_WIN_NTRAM+$400
    sta mir_nt_alias+0
    lda VT_WIN_NTRAM+$C00
    sta mir_nt_alias+1

    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda PPUDATA                 ; dummy buffered read
    ldx #0
@r_ppu:
    lda PPUDATA
    sta mir_c2p,x
    inx
    cpx #4
    bne @r_ppu

    ; Clean up scratch bytes at $2800-$2803
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #0
    sta PPUDATA
    sta PPUDATA
    sta PPUDATA
    sta PPUDATA

    ; Verify both NTRAM directions matched
    lda #1
    sta mir_nt_ok
    ldx #0
@chk_nt:
    lda mir_p2c,x
    cmp pat_p2c,x
    bne @nt_bad
    lda mir_c2p,x
    cmp pat_c2p,x
    bne @nt_bad
    inx
    cpx #4
    bne @chk_nt
    jmp @cgram
@nt_bad:
    lda #0
    sta mir_nt_ok

@cgram:
    ; --- 1C: CPU $5000/$5200 RGB555 CGRAM mirror ---
    ; Extended mode first: with $201E b3 = 0, $5200 aliases $5000 (R14).
    lda #VT_PPU_COLCOMP
    sta VT_PPU_MODE1
    lda #(VT_VID2_EXT | VT_VID2_BIT1)
    sta VT_EXT_VID2
    ldx #0
@w_cg:
    lda pat_cg50,x
    sta VT_WIN_CGRAM_BG,x
    lda pat_cg52,x
    sta VT_WIN_CGRAM_SPR,x
    inx
    cpx #4
    bne @w_cg

    ldx #0
@r_cg:
    lda VT_WIN_CGRAM_BG,x
    sta mir_cg_5000,x
    lda VT_WIN_CGRAM_SPR,x
    sta mir_cg_5200,x
    inx
    cpx #4
    bne @r_cg

    ; Read PPU $3C00 and $3E00 with no dummy read first, so byte 0 reveals
    ; whether they are unbuffered like $3F00 or buffered like VRAM.
    bit PPUSTATUS
    lda #$3C
    sta PPUADDR
    lda #$00
    sta PPUADDR
    ldx #0
@r_cg_ppu:
    lda PPUDATA
    sta mir_cg_3c00,x
    inx
    cpx #5
    bne @r_cg_ppu
    lda #$3E
    sta PPUADDR
    lda #$00
    sta PPUADDR
    ldx #0
@r_cg_ppu2:
    lda PPUDATA
    sta mir_cg_3e00,x
    inx
    cpx #5
    bne @r_cg_ppu2

    lda #0
    sta VT_EXT_VID2
    sta VT_PPU_MODE1

    ; Each window passes if it reads back through the CPU or the PPU port.
    ; CGRAM may be write-only, so this result does not affect the menu badge.
    sta mir_cg_ok
    CG_MATCH mir_cg_5000, 0, @cg_hi
    CG_MATCH mir_cg_3c00, 0, @cg_hi
    CG_MATCH mir_cg_3c00+1, 0, @cg_hi
    jmp @status
@cg_hi:
    CG_MATCH mir_cg_5200, 4, @cg_good
    CG_MATCH mir_cg_3e00, 4, @cg_good
    CG_MATCH mir_cg_3e00+1, 4, @cg_good
    jmp @status
@cg_good:
    lda #1
    sta mir_cg_ok

@status:
    lda mir_nt_ok
    beq @err
    lda #STAT_OK
    sta test_status+0
    rts
@err:
    lda #STAT_ERR
    sta test_status+0
    rts
.endproc

.proc run_test_mirrors
@rerun:
    jsr ppu_off
    jsr probe_mirrors
    jsr draw_mirrors_page
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.proc draw_mirrors_page
    jsr clear_screen
    PRINT_STR 2, 2, str_mir_title
    PRINT_STR 3, 2, str_mir_rule

    PRINT_STR 5, 2, str_nt_hdr
    lda mir_nt_ok
    jsr print_pass_fail
    PRINT_HEX4_AT 7, 3, str_p2c, mir_p2c
    PRINT_HEX4_AT 8, 3, str_c2p, mir_c2p
    PRINT_STR 9, 3, str_alias
    lda mir_nt_alias+0
    jsr print_hex
    lda #' '
    jsr putc
    lda mir_nt_alias+1
    jsr print_hex

    PRINT_STR 12, 2, str_cg_hdr
    lda mir_cg_ok
    beq @no_read
    jsr print_pass_fail
    jmp @cg_rows
@no_read:
    PUTS_ADDR str_no_read
@cg_rows:
    PRINT_HEX4_AT 14, 3, str_c50, mir_cg_5000
    PRINT_HEX4_AT 15, 3, str_c52, mir_cg_5200
    PRINT_HEX4_AT 16, 3, str_p3c, mir_cg_3c00
    PRINT_HEX4_AT 17, 3, str_p3e, mir_cg_3e00
    PRINT_STR 19, 3, str_cg_exp

    PRINT_STR 23, 2, str_mir_rule
    PRINT_STR 24, 2, str_mir_keys
    jmp ppu_on
.endproc

.segment "TEST_RODATA"
pat_p2c:       .byte $A5, $5A, $3C, $C3
pat_c2p:       .byte $5A, $A5, $C3, $3C
pat_cg50:      .byte $1F, $00, $E0, $03 ; pat_cg52 must follow (cg_compare)
pat_cg52:      .byte $00, $7C, $FF, $7F

str_mir_title: .asciiz "TEST 1: MIRRORS $3000/$5000"
str_mir_rule:  .asciiz "----------------------------"
str_nt_hdr:    .asciiz "NTRAM $3000-$3FFF: "
str_p2c:       .asciiz "P->C (A55A3CC3): "
str_c2p:       .asciiz "C->P (5AA5C33C): "
str_alias:     .asciiz "$3400/$3C00    : "
str_cg_hdr:    .asciiz "CGRAM $5000-$53FF: "
str_c50:       .asciiz "$5000(1F00E003): "
str_c52:       .asciiz "$5200(007CFF7F): "
str_p3c:       .asciiz "PPU $3C00 RAW  : "
str_p3e:       .asciiz "PPU $3E00 RAW  : "
str_no_read:   .asciiz "NO READ"
str_cg_exp:    .asciiz "(NO READ: CHECK IN TEST 5)"
str_mir_keys:  .asciiz "A:RE-RUN   B:MENU"
