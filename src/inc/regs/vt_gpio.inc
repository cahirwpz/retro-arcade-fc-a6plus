; Generated from regs/vt_gpio.toml by tools/regs.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT36x GPIO Ports A-F and pin-mux register addresses ($4144-$415E, $41E4-$41EB).
; Every port has the same four registers (R14; matches the dump and live I2C):
;   +0 DIR   1 = output
;   +1 PULL  pull/mode control
;   +2 LATCH output latch, read back as written; never shows an input level
;   +3 PIN   R: pin level on inputs, latch on outputs; W: changes output bits only
; R14 also has ports at $4140 (mux $4154) and $41E0 (mux $4159), unused in the dump.

VT_GPIO_A_DIR   = $4144 ; GPIO port A direction (LCD RESET#/D15/WR#/CS#; dump)
VT_GPIO_A_LATCH = $4146 ; GPIO port A output latch (dump, R14)
VT_GPIO_A_PIN   = $4147 ; GPIO port A pins (b1 RESET#, b4 D15, b5 WR#, b6 CS#; dump)
VT_GPIO_B_DIR   = $4148 ; GPIO port B direction (b1 LCD D/C, b6-7 I2C; observed on hw)
VT_GPIO_B_LATCH = $414A ; GPIO port B output latch (dump, R14)
VT_GPIO_B_PIN   = $414B ; GPIO port B pins (b1 LCD D/C, b6 SDA in/out, b7 SCL; observed on hw)
VT_GPIO_C_DIR   = $414C ; GPIO port C direction (LCD D0-D4; dump)
VT_GPIO_C_LATCH = $414E ; GPIO port C output latch (dump, R14)
VT_GPIO_C_PIN   = $414F ; GPIO port C pins (bits 0-4 LCD D0-D4; dump)
VT_GPIO_D_DIR   = $4150 ; GPIO port D direction (dump, R1)
VT_GPIO_D_PULL  = $4151 ; GPIO port D pull/mode control (dump)
VT_GPIO_D_LATCH = $4152 ; GPIO port D output latch (bits 3-5 3-wire serial; dump, R1, R14)
VT_GPIO_D_PIN   = $4153 ; GPIO port D pins (b0 AV-detect, b5 serial data in; dump, R1, R14)
VT_PINMUX_A     = $4155 ; pin-mux control for port A / LCD / UART (dump)
VT_PINMUX_B     = $4156 ; pin-mux control for port B (b2-5 TF SD/I2C; observed on hw)
VT_PINMUX_C     = $4157 ; pin-mux control for port C / LCD D0-D4 (dump)
VT_PINMUX_D     = $4158 ; pin-mux control for port D ($00 GPIO; dump, R1)
VT_PINMUX_E     = $415A ; pin-mux control for port E / LCD D5-D10 (dump)
VT_PINMUX_F     = $415B ; pin-mux control for port F / LCD D11-D14 / TF SD (observed on hw)
VT_PERIPH_MUX   = $415E ; peripheral mux/DMA control (b0 I2C, b2 DMA, b4 SD; observed on hw)
VT_GPIO_E_DIR   = $41E4 ; GPIO port E direction (LCD D5-D10; dump)
VT_GPIO_E_PULL  = $41E5 ; GPIO port E pull/mode control (dump)
VT_GPIO_E_LATCH = $41E6 ; GPIO port E output latch (dump, R14)
VT_GPIO_E_PIN   = $41E7 ; GPIO port E pins (b2-4 D5-D7, b5-7 D8-D10; dump)
VT_GPIO_F_DIR   = $41E8 ; GPIO port F direction (LCD D11-D14, b4-5 TF SD; observed on hw)
VT_GPIO_F_LATCH = $41EA ; GPIO port F output latch (dump, R14)
VT_GPIO_F_PIN   = $41EB ; GPIO port F pins (bits 0-3 LCD D11-D14; observed on hw)
