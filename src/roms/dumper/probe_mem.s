; Read-only probes for VT369 internal mask ROM ($1000-$1FFF) and SPI NOR XIP.

.include "dumper.inc"

.segment "CODE"

; ----------------------------------------------------------------------------
; Probe 1: VT369 4 KiB internal mask ROM ($1000-$1FFF)
; ----------------------------------------------------------------------------
.proc probe_mask_rom
    ldx #0
@head:
    lda $1000,x
    sta res_mask_head,x
    lda $1FF8,x
    sta res_mask_tail,x
    inx
    cpx #8
    bne @head

    ; Compute Fletcher-16 (mod 256) across all 4096 bytes ($1000-$1FFF).
    lda #$00
    sta ptr_lo
    sta res_mask_sum
    sta res_mask_sum+1
    lda #$10
    sta ptr_hi
    ldx #16                     ; 16 pages = 4096 bytes
@page:
    ldy #0
@byte:
    lda (ptr_lo),y
    clc
    adc res_mask_sum
    sta res_mask_sum
    clc
    adc res_mask_sum+1
    sta res_mask_sum+1
    iny
    bne @byte
    inc ptr_hi
    dex
    bne @page
    rts
.endproc

; ----------------------------------------------------------------------------
; Probe 2: SPI NOR XIP read via relocatable RAM stub at $0400
; ----------------------------------------------------------------------------
.proc probe_flash_xip
    ; Copy relocatable RAM stub from ROM to $0400.
    ldx #0
@copy:
    lda flash_stub_src,x
    sta flash_stub_ram,x
    inx
    cpx #(flash_stub_end - flash_stub_src)
    bne @copy

    ; Run each 4-byte descriptor in xip_probes into contiguous res_f3f/f7f/f20.
    lda #0
    sta tmp0                    ; descriptor offset (0, 4, 8)
    sta tmp1                    ; result offset (0, 8, 16)
@next:
    ldx tmp0
    lda xip_probes+0,x
    sta fb_base_lo
    lda xip_probes+1,x
    sta fb_base_hi
    lda xip_probes+2,x
    sta fb_src_lo
    lda xip_probes+3,x
    sta fb_src_hi
    jsr flash_stub_ram
    ldx tmp1
    ldy #0
@cp:
    lda flash_tmp,y
    sta res_f3f,x
    inx
    iny
    cpy #8
    bne @cp
    stx tmp1
    lda tmp0
    clc
    adc #4
    sta tmp0
    cmp #(xip_probes_end - xip_probes)
    bne @next
    rts
.endproc

; Position-independent routine copied to flash_stub_ram ($0400).
; Switches VT_BASE to (fb_base_lo, fb_base_hi), reads 8 bytes from (fb_src_lo),
; restores VT_BASE=$0080 (0x100000 staging slot) and 32K PRG window, returns.
flash_stub_src:
    lda #VT_PRG_512K
    sta VT_PRG_SIZE
    sta VT_PRG_BANK0
    lda fb_base_lo
    sta VT_BASE_LO
    lda fb_base_hi
    sta VT_BASE_HI
    ldy #0
@rd:
    lda (fb_src_lo),y
    sta flash_tmp,y
    iny
    cpy #8
    bne @rd
    ; Restore 0x100000 staging slot (VT_BASE=$0080, 32K MMC3 window).
    lda #$80
    sta VT_BASE_LO
    lda #$00
    sta VT_BASE_HI
    lda #VT_PRG_32K
    sta VT_PRG_SIZE
    lda #$00
    sta VT_PRG_BANK0
    lda #$01
    sta VT_PRG_BANK1
    lda #$02
    sta VT_PRG_BANK2
    lda #$03
    sta VT_PRG_BANK3
    rts
flash_stub_end:

; Copy the 512-byte flash sector reader stub to flash_stub_ram ($0400).
.proc install_flash_512_stub
    ldx #0
@copy:
    lda flash_512_stub_src,x
    sta flash_stub_ram,x
    inx
    cpx #(flash_512_stub_end - flash_512_stub_src)
    bne @copy
    rts
.endproc

; Position-independent routine copied to flash_stub_ram ($0400).
; Reads 512 bytes from flash bank (fb_base_hi:fb_base_lo) at (fb_src_hi:fb_src_lo)
; into SD_DMA_BUF ($7A00-$7BFF), then restores VT_BASE=$0080 (0x100000 staging).
flash_512_stub_src:
    lda #VT_PRG_512K
    sta VT_PRG_SIZE
    sta VT_PRG_BANK0
    lda fb_base_lo
    sta VT_BASE_LO
    lda fb_base_hi
    sta VT_BASE_HI
    ldy #0
@p0:
    lda (fb_src_lo),y
    sta SD_DMA_BUF,y
    iny
    bne @p0
    inc fb_src_hi
@p1:
    lda (fb_src_lo),y
    sta SD_DMA_BUF+$100,y
    iny
    bne @p1
    ; Restore 0x100000 staging slot (VT_BASE=$0080, 32K MMC3 window).
    lda #$80
    sta VT_BASE_LO
    lda #$00
    sta VT_BASE_HI
    lda #VT_PRG_32K
    sta VT_PRG_SIZE
    lda #$00
    sta VT_PRG_BANK0
    lda #$01
    sta VT_PRG_BANK1
    lda #$02
    sta VT_PRG_BANK2
    lda #$03
    sta VT_PRG_BANK3
    rts
flash_512_stub_end:

.segment "RODATA"

xip_probes:
    .byte $3F, $00, $F8, $9F    ; 0x07FFF8: bank_3f loader vectors
    .byte $7F, $00, $F8, $9F    ; 0x0FFFF8: bank_7f menu vectors
    .byte $00, $01, $00, $80    ; 0x200000: built-in games start
xip_probes_end:
