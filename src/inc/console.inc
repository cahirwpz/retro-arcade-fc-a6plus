; Shared PPU text console, vblank wait, and joypad polling declarations.
; Link $(BUILD)/lib/console.o and define the listed zero-page symbols in main.s.

.globalzp ptr_lo, ptr_hi
.globalzp tmp0, tmp1, tmp2, tmp3
.globalzp cur_lo, cur_hi
.globalzp row_cur, col_cur
.globalzp pad_cur, pad_prev, pad_new

.global wait_vblank, read_pad
.global ppu_off, ppu_on, set_backdrop, clear_screen, clear_nametable, set_cursor
.global putc, puts, print_hex, print_8hex, print_u32, print_4raw

.macro SET_PTR addr
    lda #<(addr)
    sta ptr_lo
    lda #>(addr)
    sta ptr_hi
.endmacro

.macro PUTS_ADDR label
    SET_PTR label
    jsr puts
.endmacro

.macro PRINT_STR row, col, label
    ldy #row
    ldx #col
    jsr set_cursor
    PUTS_ADDR label
.endmacro
