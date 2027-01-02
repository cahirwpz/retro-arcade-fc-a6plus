; Test 11: upper half of VT_RAM, CHR banking ($2012-$201A) and mirroring ($4106).
; CHR reads use PPUDATA. Every 1 KiB of OneBus banks 4-5 holds its own number at
; CHR_SIG_OFFSET (main.s).

.include "tester.inc"
.importzp prng_state

RAM_HIGH     = VT_RAM + $0800
PATTERN_SEED = $ACE1            ; any value but 0
RAM_SAVE     = VT_WRAM          ; copy of RAM_HIGH during its test
OUTER_ZERO   = VT_WRAM          ; CHR page with VT_CHR_OUTER = 0
OUTER_PPU    = VT_WRAM + $100   ; the same page 256 KiB further, as the PPU sees it
OUTER_CPU    = VT_WRAM + $200   ; and as the CPU sees it

; Results of the VT_CHR_OUTER comparison
OUTER_WRONG  = 0                ; PPU and CPU differ
OUTER_RIGHT  = 1
OUTER_SAME   = 2                ; no difference from VT_CHR_OUTER = 0: no proof

.segment "BSS"
ram_alias:      .res 1          ; DMA_BUF after a write 2 KiB above it
ram_bad:        .res 2          ; bytes of $0800-$0FFF that lost a pattern (big-endian)
chr_slots:      .res 8          ; bank number in each 1 KiB of PPU $0000-$1FFF
chr_windows:    .res 3
chr_outer:      .res 1
mir_modes:      .res 16         ; per mode: whose cookies (1-4) each nametable shows, or 0

.segment "TEST_CODE"

.proc probe_banks
    jsr probe_ram_high
    jsr probe_chr_slots
    jsr probe_chr_windows
    jsr probe_chr_outer

    jsr probe_mirroring

    ; Back to the CHR banks and mirroring of restore_safe_state.
    ldx #5
@chr:
    lda chr_default,x
    sta VT_CHR_BANK2,x
    dex
    bpl @chr
    lda #0
    sta VT_CHR_OUTER
    lda #VT_CHR_32K
    sta VT_CHR_MASK
    lda #VT_MIRROR_H
    sta VT_MIRROR
    CHECKS_STATUS banks_checks, 4
    rts
.endproc

; Check that $0800-$0FFF is 2 KiB of its own, and restore it.
.proc probe_ram_high
    ldx #$FF
    stx ram_bad+0
    stx ram_bad+1
    lda #$11
    sta DMA_BUF
    ldx DMA_BUF + $0800
    lda #$22
    sta DMA_BUF + $0800
    lda DMA_BUF
    sta ram_alias
    stx DMA_BUF + $0800
    cmp #$11
    beq @alone
    rts                         ; a mirror of $0000-$07FF would hit our variables
@alone:
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    ldx #0
@save:
.repeat 8, page
    lda RAM_HIGH + $100 * page,x
    sta RAM_SAVE + $100 * page,x
.endrepeat
    inx
    bne @save
    lda #0
    sta cnt_lo
    sta cnt_hi
    jsr @pass
    lda #$FF
    jsr @pass
    lda cnt_hi
    sta ram_bad+0
    lda cnt_lo
    sta ram_bad+1
    ldx #0
@restore:
.repeat 8, page
    lda RAM_SAVE + $100 * page,x
    sta RAM_HIGH + $100 * page,x
.endrepeat
    inx
    bne @restore
    rts

@pass:
    sta tmp0
    lda #>RAM_HIGH
    ldx #8
    jsr fill_pattern
    lda #>RAM_HIGH
    ldx #8
    jmp check_pattern
.endproc

; Fill X pages from page A on with pseudo-random bytes XOR tmp0.
.proc fill_pattern
    jsr start_pattern
@byte:
    jsr prng
    eor tmp0
    ldy #0
    sta (ptr_lo),y
    inc ptr_lo
    bne @byte
    inc ptr_hi
    dec tmp2
    bne @byte
    rts
.endproc

; Add the bytes that differ from that pattern to cnt_lo/cnt_hi.
.proc check_pattern
    jsr start_pattern
@byte:
    jsr prng
    eor tmp0
    ldy #0
    cmp (ptr_lo),y
    beq @same
    inc cnt_lo
    bne @same
    inc cnt_hi
@same:
    inc ptr_lo
    bne @byte
    inc ptr_hi
    dec tmp2
    bne @byte
    rts
.endproc

.proc start_pattern
    sta ptr_hi
    stx tmp2
    lda #0
    sta ptr_lo
    ; fall through
.endproc

; Restart the pattern. Keeps X and Y.
.proc seed_pattern
    lda #<PATTERN_SEED
    sta prng_state
    lda #>PATTERN_SEED
    sta prng_state+1
    rts
.endproc

; For each VT_MIRROR value, write 4-byte cookies to the start and end of nametables
; 0-3 in this order. Then see whose cookies each one shows.
.proc probe_mirroring
    ldx #0
    stx tmp3                    ; index into mir_modes
@mode:
    stx VT_MIRROR
    txa
    pha
    ldy #0
@write:
.repeat 4, nt
    lda nt_cookie,y
    eor #$11 * (nt + 1)
    sta VT_WIN_NTRAM + $400 * nt,y
    sta VT_WIN_NTRAM + $400 * nt + $3FC,y
.endrepeat
    iny
    cpy #4
    bne @write
.repeat 4, nt
    lda #>(VT_WIN_NTRAM + $400 * nt)
    jsr identify_nametable
.endrepeat
    pla
    tax
    inx
    cpx #4
    bne @mode
    rts
.endproc

; Store the number (1-4) of the cookies at page A, or 0 if any byte is wrong.
.proc identify_nametable
    sta ptr_hi
    clc
    adc #$03
    sta cur_hi
    lda #$00
    sta ptr_lo
    lda #$FC
    sta cur_lo
    ldx #4
@owner:
    ldy #3
@byte:
    lda nt_cookie,y
    eor owner_mask-1,x
    cmp (ptr_lo),y
    bne @next
    cmp (cur_lo),y
    bne @next
    dey
    bpl @byte
    bmi @found
@next:
    dex
    bne @owner
@found:
    txa
    ldx tmp3
    sta mir_modes,x
    inc tmp3
    rts
.endproc

; Give all six bank registers different banks and read all eight slots.
.proc probe_chr_slots
    lda #0
    sta VT_CHR_OUTER
    lda #VT_CHR_64K
    sta VT_CHR_MASK
    ldx #5
@set:
    lda chr_mixed,x
    sta VT_CHR_BANK2,x
    dex
    bpl @set
    ldx #0
@read:
    txa
    asl a
    asl a
    jsr read_signature
    sta chr_slots,x
    inx
    cpx #8
    bne @read
    rts
.endproc

; Small windows: VT_CHR_HIGH_MSK gives the bank bits above them.
.proc probe_chr_windows
    ldx #2
@case:
    lda window_mask,x
    sta VT_CHR_MASK
    lda window_bank,x
    sta VT_CHR_BANK2
    lda #$10
    jsr read_signature
    sta chr_windows,x
    dex
    bpl @case
    rts
.endproc

; Return A = bank number in the 1 KiB at PPU page A. Keeps X.
.proc read_signature
    bit PPUSTATUS
    sta PPUADDR
    lda #CHR_SIG_OFFSET
    sta PPUADDR
    lda PPUDATA                 ; buffered read
    lda PPUDATA
    rts
.endproc

; VT_CHR_OUTER moves CHR by 256 KiB, outside this ROM. Compare one page of it with
; the CPU's view of the same flash; the bytes themselves are never shown.
.proc probe_chr_outer
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL
    lda #VT_CHR_64K
    sta VT_CHR_MASK
    lda #0
    sta VT_CHR_BANK0
    sta VT_CHR_OUTER
    lda #>OUTER_ZERO
    jsr read_chr_page
    lda #$10
    sta VT_CHR_OUTER
    lda #>OUTER_PPU
    jsr read_chr_page

    ldx #0
@copy:
    lda outer_stub,x
    sta RAM_STUB,x
    inx
    cpx #(outer_stub_end - outer_stub)
    bne @copy
    jsr RAM_STUB

    ldy #OUTER_SAME
    ldx #0
@same:
    lda OUTER_PPU,x
    cmp OUTER_ZERO,x
    bne @compare
    inx
    bne @same
    beq @done
@compare:
    ldy #OUTER_WRONG
    ldx #0
@cpu:
    lda OUTER_PPU,x
    cmp OUTER_CPU,x
    bne @done
    inx
    bne @cpu
    ldy #OUTER_RIGHT
@done:
    sty chr_outer
    rts
.endproc

; Read PPU $0000-$00FF into RAM page A.
.proc read_chr_page
    sta ptr_hi
    lda #0
    sta ptr_lo
    bit PPUSTATUS
    sta PPUADDR
    sta PPUADDR
    tay
    lda PPUDATA                 ; buffered read
@loop:
    lda PPUDATA
    sta (ptr_lo),y
    iny
    bne @loop
    rts
.endproc

; RAM stub: read the 256 bytes of flash that lie 256 KiB after this ROM.
outer_stub:
    lda #VT_PRG_256K
    sta VT_PRG_CTRL
    lda #$20
    sta VT_PRG_BANK3
    lda #0
    sta VT_PRG_BANK0
    tax
@read:
    lda PRG_ROM,x
    sta OUTER_CPU,x
    inx
    bne @read
    lda #$07
    sta VT_PRG_BANK3
    lda #VT_PRG_64K
    sta VT_PRG_CTRL
    lda #BANK_PRG0
    sta VT_PRG_BANK0
    rts
outer_stub_end:

.proc run_test_banks
@rerun:
    jsr ppu_off
    jsr probe_banks
    DRAW_CHECKS str_banks_title, banks_checks
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.segment "TEST_RODATA"
; In register order: VT_CHR_BANK2-5, VT_CHR_BANK0, VT_CHR_BANK1
chr_mixed:      .byte 33, 38, 35, 44, 46, 40
chr_default:    .byte 4, 5, 6, 7, 0, 2
window_mask:    .byte $20 | VT_CHR_32K, $28 | VT_CHR_8K, $28 | VT_CHR_8K
window_bank:    .byte 1, 1, 33  ; the 8 KiB window ignores bit 5 of the last one

nt_cookie:      .byte $5A, $A5, $3C, $C3 ; XOR owner_mask of the nametable
owner_mask:     .byte $11, $22, $33, $44

str_banks_title: .asciiz "TEST 11: RAM + CHR BANKS"
banks_checks:
    CHECK "RAM +2K ALIAS", ram_alias, {$11}
    CHECK "RAM $0800 BAD", ram_bad, {0, 0}
    CHECK "CHR SLOTS 0-3", chr_slots, {46, 47, 40, 41}
    CHECK "CHR SLOTS 4-7", chr_slots+4, {33, 38, 35, 44}
    CHECK "CHR WINDOWS", chr_windows, {33, 41, 41}
    SHOW  "CHR +256K", chr_outer, 1
    NOTE  "  (0:NO 1:YES 2:NO PROOF)"
    CHECK "MIRROR $4106=0", mir_modes, {3, 4, 3, 4}
    CHECK "MIRROR $4106=1", mir_modes+4, {2, 2, 4, 4}
    CHECK "MIRROR $4106=2", mir_modes+8, {3, 4, 3, 4}
    CHECK "MIRROR $4106=3", mir_modes+12, {2, 2, 4, 4}
    .byte CHECKS_END
