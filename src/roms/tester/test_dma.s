; Test 4: VT369 extended VRAM DMA ($4024/$4034/$4014) under 1.8 and 5.4 MHz.

.include "tester.inc"

.segment "BSS"
dma_ok_21:      .res 1          ; 256B match count (0..255; $FF + flag = 256)
dma_all_21:     .res 1          ; 1 if all 256 bytes matched @ $411C=$21
dma_raw_21:     .res 4
dma_ok_a1:      .res 1
dma_all_a1:     .res 1          ; 1 if all 256 bytes matched @ $411C=$A1
dma_raw_a1:     .res 4
dma_ok_32:      .res 1          ; 32B matched count (expect $20)
dma_guard:      .res 1          ; byte 32 after 32B DMA (expect $EE)
dma_raw_32:     .res 4
dma_short_ok:   .res 1

.segment "TEST_CODE"

; Fill PPU $2800-$28FF with byte in A.
.proc fill_nt28_page
    pha
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    pla
    ldx #0
@loop:
    sta PPUDATA
    inx
    bne @loop
    rts
.endproc

; Stock firmware order: $412D = $02, then $4034, then $4024, then $4014. Writing
; $4034 reloads the $4024 low byte from its bits 7-4, so $4024 must come after it.
.proc probe_dma
    lda #VT_DMA_EXT_VRAM
    sta VT_DMA_EXT

    ; Fill DMA_BUF ($0500-$05FF) with deterministic ramp 00..FF.
    ldx #0
@fill_buf:
    txa
    sta DMA_BUF,x
    inx
    bne @fill_buf

    ; --- 4A: 256-byte VRAM DMA @ $411C=$21 ---
    lda #$AA
    jsr fill_nt28_page
    lda #VT_CPU_NES
    sta VT_CPU_CTRL
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #(VT_DMA_VRAM | VT_DMA_LEN_256)
    sta VT_DMA_CTRL
    lda #$00
    sta VT_DMA_SRC_LO
    lda #>DMA_BUF
    sta OAMDMA
    lda #0
    sta VT_DMA_CTRL
    jsr verify_256
    sta dma_ok_21
    stx dma_all_21
    ldx #0
@cp21:
    lda RAM_STUB,x
    sta dma_raw_21,x
    inx
    cpx #4
    bne @cp21

    ; --- 4B: 256-byte VRAM DMA @ $411C=$A1 (CPU5M / new DMA) ---
    lda #$55
    jsr fill_nt28_page
    lda #VT_CPU_FULL
    sta VT_CPU_CTRL
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #(VT_DMA_VRAM | VT_DMA_LEN_256)
    sta VT_DMA_CTRL
    lda #$00
    sta VT_DMA_SRC_LO
    lda #>DMA_BUF
    sta OAMDMA
    lda #0
    sta VT_DMA_CTRL
    lda #VT_CPU_NES
    sta VT_CPU_CTRL
    jsr verify_256
    sta dma_ok_a1
    stx dma_all_a1
    ldx #0
@cpa1:
    lda RAM_STUB,x
    sta dma_raw_a1,x
    inx
    cpx #4
    bne @cpa1

    ; --- 4C: 32-byte VRAM DMA from offset +$40 (@ $A1) ---
    lda #$EE
    jsr fill_nt28_page
    lda #VT_CPU_FULL
    sta VT_CPU_CTRL
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda #(VT_DMA_VRAM | VT_DMA_LEN_32)
    sta VT_DMA_CTRL
    lda #$40
    sta VT_DMA_SRC_LO
    lda #>DMA_BUF
    sta OAMDMA
    lda #0
    sta VT_DMA_CTRL
    sta VT_DMA_SRC_LO
    lda #VT_CPU_NES
    sta VT_CPU_CTRL

    ; Verify 32 bytes ($40..$5F) + guard byte 32 ($EE).
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda PPUDATA                 ; dummy read
    lda #0
    sta dma_ok_32
    ldx #0
@chk32:
    lda PPUDATA
    cpx #4
    bcs @no_save32
    sta dma_raw_32,x
@no_save32:
    sta tmp0
    txa
    clc
    adc #$40
    cmp tmp0
    bne @next32
    inc dma_ok_32
@next32:
    inx
    cpx #32
    bne @chk32
    lda PPUDATA
    sta dma_guard

    lda #0
    sta dma_short_ok
    lda dma_ok_32
    cmp #32
    bne @cleanup
    lda dma_guard
    cmp #$EE
    bne @cleanup
    lda #1
    sta dma_short_ok

@cleanup:
    lda #VT_DMA_EXT_OFF
    sta VT_DMA_EXT
    lda #0
    jsr fill_nt28_page

    lda dma_all_a1
    and dma_all_21
    and dma_short_ok
    beq @err
    lda #STAT_OK
    sta test_status+3
    rts
@err:
    lda #STAT_ERR
    sta test_status+3
    rts
.endproc

; Read 256 bytes from PPU $2800, save first 4 in RAM_STUB, return A = match
; count (clamped to $FF) and X = 1 if all 256 matched 00..FF.
.proc verify_256
    bit PPUSTATUS
    lda #$28
    sta PPUADDR
    lda #$00
    sta PPUADDR
    lda PPUDATA                 ; dummy buffered read
    lda #0
    sta tmp0                    ; matched count low
    sta tmp1                    ; mismatch flag
    ldx #0
@loop:
    lda PPUDATA
    cpx #4
    bcs @nosave
    sta RAM_STUB,x
@nosave:
    sta tmp2
    cpx tmp2
    bne @bad
    inc tmp0
    jmp @next
@bad:
    lda #1
    sta tmp1
@next:
    inx
    bne @loop
    lda tmp1
    bne @partial
    lda #$FF
    ldx #1
    rts
@partial:
    lda tmp0
    ldx #0
    rts
.endproc

.proc run_test_dma
@rerun:
    jsr ppu_off
    jsr probe_dma
    jsr draw_dma_page
    jsr wait_b_or_a
    bne @rerun
    rts
.endproc

.proc draw_dma_page
    jsr clear_screen
    PRINT_STR 2, 2, str_dma_title
    PRINT_STR 3, 2, str_dma_rule

    PRINT_STR 5, 2, str_d21_hdr
    lda dma_all_21
    jsr print_pass_fail
    PRINT_HEX4_AT 6, 3, str_raw0, dma_raw_21

    PRINT_STR 9, 2, str_da1_hdr
    lda dma_all_a1
    jsr print_pass_fail
    PRINT_HEX4_AT 10, 3, str_raw0, dma_raw_a1

    PRINT_STR 13, 2, str_d32_hdr
    lda dma_short_ok
    jsr print_pass_fail
    PRINT_HEX4_AT 14, 3, str_raw40, dma_raw_32
    PRINT_STR 15, 3, str_guard
    lda dma_ok_32
    jsr print_hex
    PUTS_ADDR str_g_end
    lda dma_guard
    jsr print_hex

    PRINT_STR 23, 2, str_dma_rule
    PRINT_STR 24, 2, str_dma_keys
    jmp ppu_on
.endproc

.segment "TEST_RODATA"
str_dma_title: .asciiz "TEST 4: EXT DMA $4024/$4034"
str_dma_rule:  .asciiz "----------------------------"
str_d21_hdr:   .asciiz "256B VRAM @ $411C=$21: "
str_da1_hdr:   .asciiz "256B VRAM @ $411C=$A1: "
str_d32_hdr:   .asciiz "32B +$40  @ $411C=$A1: "
str_raw0:      .asciiz "BYTES (00010203): "
str_raw40:     .asciiz "BYTES (40414243): "
str_guard:     .asciiz "OK:$"
str_g_end:     .asciiz "/20  GUARD(EE):$"
str_dma_keys:  .asciiz "A:RE-RUN   B:MENU"
