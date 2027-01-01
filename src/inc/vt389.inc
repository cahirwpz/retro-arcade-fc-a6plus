; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT389_INC__
__VT389_INC__ = 1

; ===== hwref/regs/vt389.toml =====
; Registers seen only on a VT389 board (R21); not known to exist on a VT369.
; See docs/boards/rtvgc300/hardware.md for how they fit together.

; --- Registers ---
VT389_LCDC_204C    = $204C ; video control 204C, written each frame ($0D, b4; role unknown)
VT389_VID_2052     = $2052 ; cleared with $2051 when leaving extended video (role unknown)
VT389_IRQ_412E     = $412E ; second raster IRQ value, written between $4101 and $4102 (role unknown)
VT389_KEY_STAT     = $415C ; key inputs, active low (gates menus on other sets in R1)
VT389_SYS_4166     = $4166 ; written $04 after LCDC setup (role unknown)
VT389_UART_RX_CTRL = $41A0 ; UART receive DMA control ($6A, then b7 pulsed)
VT389_UART_RX_HEAD = $41A1 ; receive ring write index, moved by hardware
VT389_UART_RX_PAGE = $41A2 ; receive ring RAM page (256-byte ring)
VT389_DMA_SRC_LO   = $4200 ; memory DMA source low; $4201 holds the high byte
VT389_DMA_4202     = $4202 ; memory DMA, written $00 (source bank candidate)
VT389_DMA_4203     = $4203 ; memory DMA, written $00 (source bank candidate)
VT389_DMA_4204     = $4204 ; memory DMA, written $00 (role unknown)
VT389_DMA_DST_LO   = $4205 ; memory DMA target low
VT389_DMA_DST_HI   = $4206 ; memory DMA target high ($58 = OAM window)
VT389_DMA_4209     = $4209 ; memory DMA, written $00 (role unknown)
VT389_DMA_LEN      = $420A ; memory DMA length, 4-byte units candidate
VT389_DMA_CTRL     = $420B ; memory DMA control ($00 written last; role unknown)

; --- VT389_KEY_STAT ($415C) ---
VT389_KEY_POWER  = %00000001 ; bit 0: power key
VT389_KEY_VOLUME = %00010000 ; bit 4: volume key candidate

; --- VT389_UART_RX_CTRL ($41A0) ---
VT389_UART_RX_RESET = %10000000 ; bit 7: set, then cleared, after setup

.endif
