; Test 15: probes that may freeze the console until a power cycle, one at a time.
; The screen names the probe before it runs. Code that may lose the flash runs from
; RAM_STUB. None of the probes writes to flash.
; Controls: UP/DOWN=choose, A=run, B=menu.

.include "tester.inc"

PROBE_COUNT  = 5
PROBE_ROW0   = 9
READ_TIME    = 90               ; frames to read the name of the probe
CHR_PAGES    = $20              ; 8 KiB

; VT_XIP_BUS_CTRL values: the launcher's, and those of the 36pcase menu (R20)
XIP_NORMAL   = VT_XIP_BUS_EN | VT_XIP_BUS_BIT1
XIP_NO_BIT1  = VT_XIP_BUS_EN
XIP_CPU2X    = VT_XIP_BUS_EN | VT_XIP_BUS_CPU2X
CPU_2X       = VT_CPU_5MHZ | VT_CPU_ROM6000 | VT_CPU_EXT_EN ; $C1

.segment "BSS"
frz_sel:        .res 1
frz_mask:       .res 1          ; PPUMASK while the CPU2X probe runs
frz_res:        .res 12

.segment "TEST_CODE"

.proc run_test_freeze
    lda #0
    sta frz_sel
@list:
    jsr draw_probe_list
@loop:
    jsr wait_vblank
    jsr read_pad
    lda pad_new
    and #BUTTON_B
    bne @exit
    lda pad_new
    and #BUTTON_A
    bne @run
    lda pad_new
    and #BUTTON_DOWN
    bne @down
    lda pad_new
    and #BUTTON_UP
    beq @loop
    dec frz_sel
    bpl @list
    lda #(PROBE_COUNT - 1)
    sta frz_sel
    bne @list
@down:
    inc frz_sel
    lda frz_sel
    cmp #PROBE_COUNT
    bcc @list
    lda #0
    sta frz_sel
    beq @list
@run:
    jsr announce_probe
    jsr run_probe
    jsr restore_safe_state
    jsr draw_probe_result
    jsr wait_b_or_a
    bne @run
    jmp @list
@exit:
    rts
.endproc

.proc run_probe
    lda frz_sel
    asl a
    tax
    lda probe_vec+1,x
    pha
    lda probe_vec,x
    pha
    rts
.endproc

.proc draw_probe_list
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 2, 2, str_frz_title
    PRINT_STR 3, 2, str_frz_rule
    PRINT_STR 5, 2, str_frz_warn1
    PRINT_STR 6, 2, str_frz_warn2
    lda #0
    sta tmp0
@row:
    lda tmp0
    asl a
    adc #PROBE_ROW0             ; carry is clear
    tay
    ldx #2
    jsr set_cursor
    lda tmp0
    cmp frz_sel
    bne @not_selected
    lda #'>'
    jsr putc
    jmp @name
@not_selected:
    lda #' '
    jsr putc
@name:
    lda #' '
    jsr putc
    lda tmp0
    jsr print_probe_name
    inc tmp0
    lda tmp0
    cmp #PROBE_COUNT
    bcc @row
    PRINT_STR 24, 2, str_frz_keys
    jmp ppu_on
.endproc

; Print the name of probe A.
.proc print_probe_name
    asl a
    tax
    lda probe_names,x
    sta ptr_lo
    lda probe_names+1,x
    sta ptr_hi
    jmp puts
.endproc

.proc announce_probe
    jsr ppu_off
    jsr clear_screen
    PRINT_STR 10, 2, str_frz_running
    ldy #12
    ldx #4
    jsr set_cursor
    lda frz_sel
    jsr print_probe_name
    PRINT_STR 15, 2, str_frz_stuck1
    PRINT_STR 16, 2, str_frz_stuck2
    jsr ppu_on
    lda #READ_TIME
    sta tmp0
@wait:
    jsr wait_vblank
    dec tmp0
    bne @wait
    rts
.endproc

.proc draw_probe_result
    lda frz_sel
    asl a
    tax
    lda probe_names,x
    sta chk_title
    lda probe_names+1,x
    sta chk_title+1
    lda probe_checks,x
    sta chk_table
    lda probe_checks+1,x
    sta chk_table+1
    jmp draw_checks
.endproc

; --- CPU2X as the 36pcase menu sets it ---
.proc probe_cpu2x_off
    lda #0
    beq probe_cpu2x
.endproc

.proc probe_cpu2x_on
    lda #MASK_BG
    ; fall through
.endproc

.proc probe_cpu2x
    sta frz_mask
    jsr wait_vblank
    lda frz_mask
    sta PPUMASK
    ldx #0
@copy:
    lda cpu2x_stub,x
    sta RAM_STUB,x
    inx
    cpx #(cpu2x_stub_end - cpu2x_stub)
    bne @copy
    jmp RAM_STUB
.endproc

; Count loops per frame at normal speed and with CPU2X, and read flash with CPU2X.
cpu2x_stub:
    jsr RAM_STUB + (count_frame - cpu2x_stub)
    sta frz_res+0
    stx frz_res+1
    lda #CPU_2X
    sta VT_CPU_CTRL
    lda #XIP_NO_BIT1
    sta VT_XIP_BUS_CTRL
    lda #XIP_CPU2X
    sta VT_XIP_BUS_CTRL
    jsr RAM_STUB + (count_frame - cpu2x_stub)
    sta frz_res+2
    stx frz_res+3
    ldx #3
@read:
    lda PRG_ROM,x
    sta frz_res+4,x
    dex
    bpl @read
    lda #XIP_NO_BIT1
    sta VT_XIP_BUS_CTRL
    lda #XIP_NORMAL
    sta VT_XIP_BUS_CTRL
    lda #VT_CPU_NES
    sta VT_CPU_CTRL
    rts

; Count loops between two vblanks: A = high byte, X = low byte.
count_frame:
    ldx #0
    stx cnt_hi
    bit PPUSTATUS
@edge:
    bit PPUSTATUS
    bpl @edge
@count:
    inx
    bne @same
    inc cnt_hi
@same:
    bit PPUSTATUS
    bpl @count
    lda cnt_hi
    rts
cpu2x_stub_end:

; --- CHR-RAM: write a cookie to PPU $0000 and read it back. Then write 8 KiB patterns
; through PPUDATA and VT_WRAM, and check every byte on the other side. ---
.proc probe_chrram_mode
    jsr ppu_off
    lda #VT_BANK_CHRRAM
    sta VT_BANK_MODE
    jsr try_chrram
    lda #0
    sta VT_BANK_MODE
    rts
.endproc

.proc probe_chrram_mapper
    jsr ppu_off
    lda #VT_MAPPER_CHRRAM
    sta VT_MAPPER_CTRL
    jsr try_chrram
    lda #0
    sta VT_MAPPER_CTRL
    rts
.endproc

.proc try_chrram
    ldy #0
    jsr try_cookie
    lda #MMC3_WRAM_EN
    sta MMC3_WRAM_CTRL

    lda #0                      ; PPU to CPU
    sta tmp0
    sta cnt_lo
    sta cnt_hi
    jsr fill_chr
    lda #>VT_WRAM
    ldx #CHR_PAGES
    jsr check_pattern
    lda cnt_hi
    sta frz_res+4
    lda cnt_lo
    sta frz_res+5

    lda #0                      ; CPU to PPU, inverted
    sta cnt_lo
    sta cnt_hi
    lda #$FF
    sta tmp0
    lda #>VT_WRAM
    ldx #CHR_PAGES
    jsr fill_pattern
    jsr check_chr
    lda cnt_hi
    sta frz_res+6
    lda cnt_lo
    sta frz_res+7

    lda #8                      ; the 1 KiB banks after the first 8 KiB
    sta VT_CHR_BANK0
    ldy #8
    ; fall through
.endproc

; Write the cookie to PPU $0000 and read it back into frz_res + Y.
.proc try_cookie
    jsr aim_chr
@write:
    lda chrram_marks,x
    sta PPUDATA
    inx
    cpx #4
    bne @write
    jsr aim_chr
    lda PPUDATA                 ; buffered read
@read:
    lda PPUDATA
    sta frz_res,y
    iny
    inx
    cpx #4
    bne @read
    rts
.endproc

; fill_pattern and check_pattern (test_banks.s) for PPU $0000-$1FFF
.proc fill_chr
    jsr aim_chr
@byte:
    jsr prng
    eor tmp0
    sta PPUDATA
    inx
    bne @byte
    dec tmp2
    bne @byte
    rts
.endproc

.proc check_chr
    jsr aim_chr
    lda PPUDATA                 ; buffered read
@byte:
    jsr prng
    eor tmp0
    cmp PPUDATA
    beq @same
    inc cnt_lo
    bne @same
    inc cnt_hi
@same:
    inx
    bne @byte
    dec tmp2
    bne @byte
    rts
.endproc

; Aim PPUADDR at $0000 and start the pattern. Returns X = 0; keeps Y.
.proc aim_chr
    bit PPUSTATUS
    ldx #0
    stx PPUADDR
    stx PPUADDR
    lda #CHR_PAGES
    sta tmp2
    jmp seed_pattern
.endproc

; --- VT_EXT_ROM_BANK: does the flash at $8000 change? ---
.proc probe_rom_bank
    ldx #0
@copy:
    lda rom_bank_stub,x
    sta RAM_STUB,x
    inx
    cpx #(rom_bank_stub_end - rom_bank_stub)
    bne @copy
    jmp RAM_STUB
.endproc

rom_bank_stub:
    lda #$01
    sta VT_EXT_ROM_BANK
    ldx #3
@one:
    lda PRG_ROM,x
    sta frz_res,x
    dex
    bpl @one
    lda #$80
    sta VT_EXT_ROM_BANK
    ldx #3
@high:
    lda PRG_ROM,x
    sta frz_res+4,x
    dex
    bpl @high
    lda #$00
    sta VT_EXT_ROM_BANK
    rts
rom_bank_stub_end:

.segment "TEST_RODATA"
chrram_marks:   .byte $5A, $A5, $3C, $C3

probe_vec:      .word probe_cpu2x_off - 1, probe_cpu2x_on - 1, probe_chrram_mode - 1
                .word probe_chrram_mapper - 1, probe_rom_bank - 1
probe_names:    .word str_p_2x_off, str_p_2x_on, str_p_mode, str_p_mapper, str_p_rom
probe_checks:   .word cpu2x_checks, cpu2x_checks, chrram_checks, chrram_checks, rom_checks

str_p_2x_off:   .asciiz "2X CPU, $411F, BLACK"
str_p_2x_on:    .asciiz "2X CPU, $411F, PICTURE"
str_p_mode:     .asciiz "CHR-RAM BY $4105"
str_p_mapper:   .asciiz "CHR-RAM BY $411D"
str_p_rom:      .asciiz "ROM BANK $411E"

cpu2x_checks:
    SHOW  "LOOPS AT 1X", frz_res+0, 2
    SHOW  "LOOPS WITH 2X", frz_res+2, 2
    NOTE  " ($411C = $C1 ALSO GIVES 3X)"
    CHECK "FLASH READ", frz_res+4, {"BNK4"}
    .byte CHECKS_END
chrram_checks:
    SHOW  "PPU $0000", frz_res, 4
    NOTE  " (5AA53CC3: WRITABLE)"
    SHOW  "$6000 DIFFERS", frz_res+4, 2
    SHOW  " WRITTEN BY CPU", frz_res+6, 2
    NOTE  " (BYTES OF 2000. 0000: SAME)"
    SHOW  "CHR BANK 8", frz_res+8, 4
    NOTE  " (5AA53CC3: RAM, ELSE ROM)"
    .byte CHECKS_END
rom_checks:
    SHOW  "$411E=$01", frz_res, 4
    SHOW  "$411E=$80", frz_res+4, 4
    NOTE  " (424E4B34: NO EFFECT)"
    .byte CHECKS_END

str_frz_title:   .asciiz "TEST 15: MAY FREEZE"
str_frz_rule:    .asciiz "----------------------------"
str_frz_warn1:   .asciiz "IF THE CONSOLE FREEZES, TURN"
str_frz_warn2:   .asciiz "IT OFF. FLASH IS NOT WRITTEN"
str_frz_keys:    .asciiz "UP/DN:SEL  A:RUN  B:MENU"
str_frz_running: .asciiz "RUNNING:"
str_frz_stuck1:  .asciiz "NO RESULT IN A FEW SECONDS:"
str_frz_stuck2:  .asciiz "IT FROZE. NOTE THIS PROBE."
