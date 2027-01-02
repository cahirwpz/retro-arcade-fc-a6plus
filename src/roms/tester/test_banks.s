; Test 11: upper half of VT_RAM, CHR banking ($2012-$201A) and mirroring ($4106).
; CHR reads use PPUDATA. Every 1 KiB of OneBus banks 4-5 holds its own number at
; CHR_SIG_OFFSET (main.s).

.include "tester.inc"

RAM_HIGH     = VT_RAM + $0800
OUTER_ZERO   = VT_WRAM          ; CHR page with VT_CHR_OUTER = 0
OUTER_PPU    = VT_WRAM + $100   ; the same page 256 KiB further, as the PPU sees it
OUTER_CPU    = VT_WRAM + $200   ; and as the CPU sees it

; Results of the VT_CHR_OUTER comparison
OUTER_WRONG  = 0                ; PPU and CPU differ
OUTER_RIGHT  = 1
OUTER_SAME   = 2                ; no difference from VT_CHR_OUTER = 0: no proof

.segment "BSS"
ram_alias:      .res 1          ; DMA_BUF after a write 2 KiB above it
ram_bad:        .res 1          ; bytes that did not hold $A5 and $5A, at most $FF
chr_slots:      .res 8          ; bank number in each 1 KiB of PPU $0000-$1FFF
chr_windows:    .res 3
chr_outer:      .res 1
mir_modes:      .res 16         ; last write seen at $3000, $3400, $3800, $3C00

.segment "TEST_CODE"

.proc probe_banks
    jsr probe_ram_high
    jsr probe_chr_slots
    jsr probe_chr_windows
    jsr probe_chr_outer

    ldy #0
    ldx #0
@mode:
    stx VT_MIRROR
.repeat 4, nt
    lda #$11 * (nt + 1)
    sta VT_WIN_NTRAM + $400 * nt
.endrepeat
.repeat 4, nt
    lda VT_WIN_NTRAM + $400 * nt
    sta mir_modes,y
    iny
.endrepeat
    inx
    cpx #4
    bne @mode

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

; Write and read back $0800-$0FFF, and restore every byte.
.proc probe_ram_high
    lda #$11
    sta DMA_BUF
    ldx DMA_BUF + $0800
    lda #$22
    sta DMA_BUF + $0800
    lda DMA_BUF
    sta ram_alias
    stx DMA_BUF + $0800
    ldx #$FF
    cmp #$11
    bne @done                   ; a mirror of $0000-$07FF would hit our variables

    lda #<RAM_HIGH
    sta ptr_lo
    lda #>RAM_HIGH
    sta ptr_hi
    ldy #0
    sty tmp0
@byte:
    lda (ptr_lo),y
    tax
    lda #$A5
    sta (ptr_lo),y
    cmp (ptr_lo),y
    bne @bad
    lda #$5A
    sta (ptr_lo),y
    cmp (ptr_lo),y
    beq @restore
@bad:
    lda tmp0
    cmp #$FF
    beq @restore
    inc tmp0
@restore:
    txa
    sta (ptr_lo),y
    iny
    bne @byte
    inc ptr_hi
    lda ptr_hi
    cmp #>(RAM_HIGH + $0800)
    bne @byte
    ldx tmp0
@done:
    stx ram_bad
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

str_banks_title: .asciiz "TEST 11: RAM + CHR BANKS"
banks_checks:
    CHECK "RAM +2K ALIAS", ram_alias, {$11}
    CHECK "RAM $0800 BAD", ram_bad, {$00}
    CHECK "CHR SLOTS 0-3", chr_slots, {46, 47, 40, 41}
    CHECK "CHR SLOTS 4-7", chr_slots+4, {33, 38, 35, 44}
    CHECK "CHR WINDOWS", chr_windows, {33, 41, 41}
    SHOW  "CHR +256K", chr_outer, 1
    NOTE  "  (0:NO 1:YES 2:NO PROOF)"
    CHECK "MIRROR $4106=0", mir_modes, {$33, $44, $33, $44}
    CHECK "MIRROR $4106=1", mir_modes+4, {$22, $22, $44, $44}
    SHOW  "MIRROR $4106=2", mir_modes+8, 4
    SHOW  "MIRROR $4106=3", mir_modes+12, 4
    .byte CHECKS_END
