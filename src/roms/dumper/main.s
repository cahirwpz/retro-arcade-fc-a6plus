; A6Plus VT369 diagnostic, 4 KiB internal mask ROM dumper, and 8 MiB SPI NOR
; flash dumper (legacy iNES mapper 4 / MMC3, 32 KiB PRG + 32 KiB CHR).
; Writes only to preallocated /MASKROM.BIN and /FLASH.BIN slots when their
; sentinel and LBA stamps match; never writes to SPI NOR flash.

.include "dumper.inc"

.segment "HEADER"
.byte $4E, $45, $53, $1A, 2, 4, $40, $00
.res 8, 0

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
hex_off:        .res 1
hex_rows:       .res 1
row_cur:        .res 1
col_cur:        .res 1
page_id:        .res 1          ; 0=summary, 1-2=mask hex, 3=I2C $E0/$E1
pad_cur:        .res 1
pad_prev:       .res 1
pad_new:        .res 1
; Flash RAM stub arguments
fb_base_lo:     .res 1
fb_base_hi:     .res 1
fb_src_lo:      .res 1
fb_src_hi:      .res 1
; SD/MMC driver state
sd_is_sdhc:     .res 1
sd_rca_lo:      .res 1
sd_rca_hi:      .res 1
sd_err_step:    .res 1          ; 0=OK, 1..9=failed init/read step
sd_lba:         .res 4
sd_arg:         .res 4
; 8 MiB flash dumper loop counters
fl_blk:         .res 1          ; 0..127 (64 KiB block)
fl_sub:         .res 1          ; 0..7 (8 KiB bank within 64 KiB block)
fl_sec:         .res 1          ; sector counter within bank/block
; Bit-banged I2C $E0/$E1 state
i2c_dir:        .res 1
i2c_byte:       .res 1
i2c_cnt:        .res 1
i2c_dly:        .res 1

; ----------------------------------------------------------------------------
; RAM ($0400-$07FF)
; ----------------------------------------------------------------------------
.segment "BSS"
flash_stub_ram: .res 128        ; $0400-$047F: copied flash bank reader stub
flash_tmp:      .res 8          ; $0480-$0487: 8 bytes read by flash_stub_ram

; Probe result buffers
res_mask_head:  .res 8          ; $1000-$1007
res_mask_tail:  .res 8          ; $1FF8-$1FFF
res_mask_sum:   .res 2          ; Fletcher-16 over $1000-$1FFF
res_f3f:        .res 8          ; 0x07FFF8 (loader vectors)
res_f7f:        .res 8          ; 0x0FFFF8 (menu vectors)
res_f20:        .res 8          ; 0x200000 (built-in game bank start)
res_mbr_ok:     .res 1          ; 1=55AA ok, 0=fail/skipped
res_mbr_p1:     .res 4          ; partition 1 start LBA from MBR
res_pre_mbr:    .res 1          ; 1=LBA 0 readable before sd_init
res_sd_stat:    .res 1          ; VT_SD_CMD_STAT snapshot on init error
res_mask_ok:    .res 1          ; 1=sentinel+LBA match, 0=mismatch/err
res_mask_raw:   .res 4          ; first 4 bytes read from mask_lba
res_flash_ok:   .res 1          ; 1=sentinel+LBA match, 0=mismatch/err
res_flash_raw:  .res 4          ; first 4 bytes read from flash_lba
res_wr_ok:      .res 1          ; 1=all 4096 bytes written & verified
res_wr_err:     .res 1          ; mismatch/error count during read-back
res_wr_sum:     .res 2          ; Fletcher-16 over read-back /MASKROM.BIN
res_wr_431c:    .res 1          ; VT_SD_DMA_STAT value observed on write DMA
res_wr_431d:    .res 1          ; VT_SD_431D value observed on write DMA
res_fl_done:    .res 1          ; 0=idle, 1=8M OK, 2=8M error
res_fl_err:     .res 1          ; DMA timeout count during 8M dump/verify
res_fl_wsum:    .res 2          ; Fletcher-16 over 8M read from SPI NOR
res_fl_rsum:    .res 2          ; Fletcher-16 over 8M read back from SD
res_gpio_b:     .res 1          ; VT_GPIO_B_IN ($414A)
res_gpio_f:     .res 1          ; VT_GPIO_F_IN ($41EA)
res_i2c_ack:    .res 1          ; bit0=$E0, bit1=reg08, bit2=$E1, bit3=$C1 ACK
res_i2c_08:     .res 8          ; I2C $E0/$E1 reg $08 (8 bytes)
res_i2c_09:     .res 8          ; I2C $E0/$E1 reg $09 (8 bytes)
res_i2c_c1:     .res 64         ; I2C $E0/$E1 reg $C1 (60B stubs + 4B)
res_i2c_low:    .res 16         ; I2C $E0/$E1 single-byte regs $00-$0F

; ----------------------------------------------------------------------------
; Entry point and probe runner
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
    sta VT_IRQ_DISABLE
    sta VT_DMA_CTRL

    ; Wait 2 vblanks for PPU warmup.
    bit PPUSTATUS
@wait1:
    bit PPUSTATUS
    bpl @wait1
@wait2:
    bit PPUSTATUS
    bpl @wait2

    ; Clear zero page ($00-$FF) and probe RAM ($0400-$07FF).
    lda #0
    tax
@clr_ram:
    sta $00,x
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    inx
    bne @clr_ram

    ; Configure standard MMC3 CHR/PRG banking.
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

    ; Load high-contrast palette (blue backdrop, white text).
    bit PPUSTATUS
    lda #$3F
    sta PPUADDR
    lda #$00
    sta PPUADDR
    ldx #0
@pal:
    lda palette,x
    sta PPUDATA
    inx
    cpx #32
    bne @pal

rerun_all:
    jsr run_probes
    jsr draw_current_page
    jsr read_pad                ; absorb buttons held from menu launch

main_loop:
    jsr wait_vblank
    jsr read_pad
    lda pad_new
    and #BUTTON_START           ; START: dump 8 MiB SPI NOR to /FLASH.BIN
    beq @chk_a
    lda page_id
    bne @chk_a
    lda res_mbr_ok
    beq @chk_a
    lda res_flash_ok
    beq @chk_a
    jsr dump_flash_8m
    jsr draw_current_page
    jsr read_pad
    jmp main_loop
@chk_a:
    lda pad_new
    and #BUTTON_A               ; A: re-run probes
    bne rerun_all
    lda pad_new
    and #(BUTTON_B | BUTTON_SELECT) ; B or SELECT: cycle page
    beq main_loop
    inc page_id
    lda page_id
    cmp #4
    bcc @draw
    lda #0
    sta page_id
@draw:
    jsr draw_current_page
    jmp main_loop
.endproc

.proc interrupt
    rti
.endproc

.proc run_probes
    jsr ppu_off
    jsr probe_mask_rom
    jsr probe_flash_xip
    jsr probe_sd_card
    jsr dump_mask_rom
    jsr probe_i2c_e0
    lda VT_GPIO_B_IN
    sta res_gpio_b
    lda VT_GPIO_F_IN
    sta res_gpio_f
    rts
.endproc

; ----------------------------------------------------------------------------
; Shared ROM configuration, sentinels, and hardware tables
; ----------------------------------------------------------------------------
.segment "RODATA"

; Patched in the card copy by `src/roms/dumper/mkcard.py` (magic + mask_lba + flash_lba).
slot_cfg:
    .byte "A6PCFG01"
slot_mask_lba:
    .dword 0
slot_flash_lba:
    .dword 0

mask_sentinel:
    .byte "A6P_MASK_SLOT_00"
flash_sentinel:
    .byte "A6P_FLASH_SLOT00"

banks_init:
    .byte 0, 2, 4, 5, 6, 7, 0, 1

palette:
.repeat 8
    .byte $02, $0F, $30, $11
.endrepeat

; ----------------------------------------------------------------------------
; Vectors and CHR font (Base Seven Mono 8x8, MIT-0)
; ----------------------------------------------------------------------------
.segment "VECTORS"
.word interrupt, reset, interrupt

.segment "CHR"
.incbin "assets/base7mono8x8.chr"
.res $8000 - $1000, 0

.segment "PRGPAD"
.res $6000, $FF
