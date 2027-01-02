; VT DMA helpers of the cpu and video testers.

.include "tester.inc"

.segment "TEST_CODE"

; Set the PPU address to A (high), X (low).
.proc set_ppu_addr
    bit PPUSTATUS
    sta PPUADDR
    stx PPUADDR
    rts
.endproc

; Start a DMA: A = VT_DMA_CTRL value, X = source low, Y = source high.
; VT_DMA_CTRL reloads bits 7-4 of VT_DMA_SRC_LO, so the order matters.
.proc start_dma
    sta VT_DMA_CTRL
    stx VT_DMA_SRC_LO
    sty OAMDMA
    rts
.endproc

.proc stop_dma
    lda #0
    sta VT_DMA_CTRL
    sta VT_DMA_SRC_LO
    sta VT_DMA_EXT
    rts
.endproc
