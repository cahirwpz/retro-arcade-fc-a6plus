; Shared equates, zero-page/RAM symbols, and cross-module declarations
; for the A6Plus VT369 probe, 4 KiB mask ROM, and 8 MiB SPI NOR dumper ROM.

.include "ppu.inc"
.include "apu.inc"
.include "mmc3.inc"
.include "vt_ppu.inc"
.include "vt_sys.inc"
.include "vt_gpio.inc"
.include "vt_storage.inc"

; Zero page (defined in main.s)
.globalzp ptr_lo, ptr_hi
.globalzp tmp0, tmp1, tmp2, tmp3
.globalzp cur_lo, cur_hi
.globalzp hex_off, hex_rows
.globalzp row_cur, col_cur
.globalzp page_id
.globalzp pad_cur, pad_prev, pad_new
.globalzp fb_base_lo, fb_base_hi, fb_src_lo, fb_src_hi
.globalzp sd_is_sdhc, sd_rca_lo, sd_rca_hi, sd_err_step
.globalzp sd_lba, sd_arg
.globalzp fl_blk, fl_sub, fl_sec
.globalzp i2c_dir, i2c_byte, i2c_cnt, i2c_dly

; RAM buffers ($0400-$07FF, defined in main.s)
.global flash_stub_ram, flash_tmp
.global res_mask_head, res_mask_tail, res_mask_sum
.global res_f3f, res_f7f, res_f20
.global res_mbr_ok, res_mbr_p1, res_pre_mbr, res_sd_stat
.global res_mask_ok, res_mask_raw
.global res_flash_ok, res_flash_raw
.global res_wr_ok, res_wr_err, res_wr_sum, res_wr_431c, res_wr_431d
.global res_fl_done, res_fl_err, res_fl_wsum, res_fl_rsum
.global res_gpio_b, res_gpio_f
.global res_i2c_ack, res_i2c_08, res_i2c_09, res_i2c_c1, res_i2c_low

; 512-byte SD DMA sector buffer in WRAM (matches stock bank_3d LDR_SEC_BUF)
SD_DMA_BUF = $7A00

; Patched card-slot config and sentinels (defined in main.s)
.global slot_mask_lba, slot_flash_lba
.global mask_sentinel, flash_sentinel

; Console / PPU / joypad (console.s)
.global wait_vblank, read_pad
.global ppu_off, ppu_on, set_backdrop, clear_screen, set_cursor
.global putc, puts, print_hex, print_8hex, print_u32, print_4raw

; Memory & flash probes (probe_mem.s)
.global probe_mask_rom, probe_flash_xip, install_flash_512_stub

; Read-only SD/MMC driver and probes (sd_mmc.s)
.global probe_sd_card, sd_init, sd_read_sector

; SD write DMA, 4 KiB mask ROM dumper, and 8 MiB flash dumper (sd_write.s)
.global dump_mask_rom, dump_flash_8m, sd_write_sector

; Read-only bit-banged I2C $E0/$E1 probe (i2c_probe.s)
.global probe_i2c_e0

; Screen renderers (ui.s)
.global draw_current_page, draw_flash_progress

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
