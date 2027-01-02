; Shared PPU text rendering, vblank wait, and joypad polling helpers.

.include "ppu.inc"
.include "apu.inc"
.include "console.inc"

.segment "CODE"

; ----------------------------------------------------------------------------
; Wait for vblank flag (with rendering enabled or disabled)
; ----------------------------------------------------------------------------
.proc wait_vblank
    bit PPUSTATUS
@loop:
    bit PPUSTATUS
    bpl @loop
    rts
.endproc

; ----------------------------------------------------------------------------
; Controller 1 shift-register poll ($4016)
; ----------------------------------------------------------------------------
.proc read_pad
    lda #JOY_STROBE
    sta JOY1
    lda #0
    sta JOY1
    ldx #8
@bit:
    lda JOY1
    lsr a
    rol pad_cur
    dex
    bne @bit
    lda pad_prev
    eor #$FF
    and pad_cur
    sta pad_new
    lda pad_cur
    sta pad_prev
    rts
.endproc

; ----------------------------------------------------------------------------
; Screen text helpers (rendering must be OFF while writing PPU)
; ----------------------------------------------------------------------------
.proc ppu_off
    jsr wait_vblank
    lda #0
    sta PPUMASK
    sta PPUCTRL
    rts
.endproc

.proc ppu_on
    jsr wait_vblank
    lda #0
    sta PPUSCROLL
    sta PPUSCROLL
    sta PPUCTRL
    lda #MASK_BG                ; show BG + leftmost 8 px
    sta PPUMASK
    rts
.endproc

; Set universal backdrop color ($3F00) while PPU rendering is OFF.
; Leaves PPUADDR outside $3Fxx so the PPU displays $3F00.
.proc set_backdrop
    pha
    bit PPUSTATUS
    lda #$3F
    sta PPUADDR
    lda #$00
    sta PPUADDR
    pla
    sta PPUDATA
    lda #$20
    sta PPUADDR
    lda #$00
    sta PPUADDR
    rts
.endproc

.proc clear_screen
    lda #$20
    ; fall through
.endproc

; Clear the nametable at PPU page A.
.proc clear_nametable
    bit PPUSTATUS
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #0                      ; tile 0 = space
    ldy #4
    ldx #0
@loop:
    sta PPUDATA
    inx
    bne @loop
    dey
    bne @loop
    rts
.endproc

; Set cursor to (row = Y, col = X) inside nametable $2000.
.proc set_cursor
    sty row_cur
    stx col_cur
    ; addr = $2000 + row * 32 + col
    lda #0
    sta cur_hi
    tya
    asl a
    rol cur_hi
    asl a
    rol cur_hi
    asl a
    rol cur_hi
    asl a
    rol cur_hi
    asl a
    rol cur_hi
    clc
    adc col_cur
    sta cur_lo
    lda cur_hi
    adc #$20
    bit PPUSTATUS
    sta PPUADDR
    lda cur_lo
    sta PPUADDR
    rts
.endproc

; Print ASCII character in A to PPU (tile = A - $20).
.proc putc
    sec
    sbc #$20
    sta PPUDATA
    rts
.endproc

; Print NUL-terminated ASCII string at (ptr_lo, ptr_hi).
.proc puts
    ldy #0
@loop:
    lda (ptr_lo),y
    beq @done
    sty tmp2
    jsr putc
    ldy tmp2
    iny
    bne @loop
@done:
    rts
.endproc

; Print byte in A as 2 uppercase hex chars.
.proc print_hex
    pha
    lsr a
    lsr a
    lsr a
    lsr a
    tax
    lda hex_chars,x
    jsr putc
    pla
    and #$0F
    tax
    lda hex_chars,x
    jmp putc
.endproc

; Print 8 bytes at (ptr_lo, ptr_hi) separated by single spaces.
.proc print_8hex
    ldy #0
@loop:
    sty tmp3
    lda (ptr_lo),y
    jsr print_hex
    ldy tmp3
    cpy #7
    beq @done
    lda #' '
    jsr putc
    ldy tmp3
    iny
    bne @loop
@done:
    rts
.endproc

; Print 32-bit little-endian value at (ptr_lo, ptr_hi) as 8 hex digits MSB first.
.proc print_u32
    ldy #3
@loop:
    sty tmp3
    lda (ptr_lo),y
    jsr print_hex
    ldy tmp3
    dey
    bpl @loop
    rts
.endproc

; Print 4 raw bytes at (ptr_lo, ptr_hi) in byte order (0..3).
.proc print_4raw
    ldy #0
@loop:
    sty tmp3
    lda (ptr_lo),y
    jsr print_hex
    ldy tmp3
    iny
    cpy #4
    bne @loop
    rts
.endproc

.segment "RODATA"

hex_chars:
    .byte "0123456789ABCDEF"
