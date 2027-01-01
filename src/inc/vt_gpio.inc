; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_GPIO_INC__
__VT_GPIO_INC__ = 1

; ===== hwref/regs/vt_gpio.toml =====
; VT36x GPIO Ports A-F and pin-mux register addresses and bit definitions.
; Every port has the same four registers (R14; matches the dump and live I2C):
;   +0 DIR   1 = output
;   +1 PULL  pull/mode control
;   +2 LATCH output latch, read back as written; never shows an input level
;   +3 PIN   R: pin level on inputs, latch on outputs; W: changes output bits only
; Ports P0 ($4140, mux $4154) and P5 ($41E0, mux $4159) have no A6Plus use (R14, R18-R23).
; Logical LCD assignments live in docs/boards/a6plus/panel.md.

; --- Registers ---
VT_XIO_CTRL      = $410D ; VT02+ extra I/O direction/enable (R1, R19)
VT_XIO_01        = $410E ; VT02+ extra I/O ports 0 and 1 (R1)
VT_XIO_23        = $410F ; VT02+ extra I/O ports 2 and 3 (R1, R19)
VT_GPIO_P0_DIR   = $4140 ; GPIO port P0 direction (R14, R19, R21)
VT_GPIO_P0_PULL  = $4141 ; GPIO port P0 pull/mode control (R14)
VT_GPIO_P0_LATCH = $4142 ; GPIO port P0 output latch (R14, R19, R21)
VT_GPIO_P0_PIN   = $4143 ; GPIO port P0 pins (R14)
VT_GPIO_A_DIR    = $4144 ; GPIO port A direction (LCD RESET#/D15/WR#/CS#; dump)
VT_GPIO_A_PULL   = $4145 ; GPIO port A pull/mode control (R14, R19)
VT_GPIO_A_LATCH  = $4146 ; GPIO port A output latch (dump, R14)
VT_GPIO_A_PIN    = $4147 ; GPIO port A pins (b1 RESET#, b4 D15, b5 WR#, b6 CS#; dump)
VT_GPIO_B_DIR    = $4148 ; GPIO port B direction (b1 LCD D/C, b6-7 I2C; observed on hw)
VT_GPIO_B_PULL   = $4149 ; GPIO port B pull/mode control (R14, R19, R21)
VT_GPIO_B_LATCH  = $414A ; GPIO port B output latch (dump, R14)
VT_GPIO_B_PIN    = $414B ; GPIO port B pins (b1 LCD D/C, b6 SDA in/out, b7 SCL; observed on hw)
VT_GPIO_C_DIR    = $414C ; GPIO port C direction (LCD D0-D4; dump)
VT_GPIO_C_PULL   = $414D ; GPIO port C pull/mode control (R14, R20, R21, R24)
VT_GPIO_C_LATCH  = $414E ; GPIO port C output latch (dump, R14)
VT_GPIO_C_PIN    = $414F ; GPIO port C pins (bits 0-4 LCD D0-D4; dump)
VT_GPIO_D_DIR    = $4150 ; GPIO port D direction (dump, R1)
VT_GPIO_D_PULL   = $4151 ; GPIO port D pull/mode control (dump)
VT_GPIO_D_LATCH  = $4152 ; GPIO port D output latch (bits 3-5 3-wire serial; dump, R1, R14)
VT_GPIO_D_PIN    = $4153 ; GPIO port D pins (b0 AV-detect, b5 serial data in; dump, R1, R14)
VT_PINMUX_P0     = $4154 ; pin-mux control for port P0 (R14, R19, R21)
VT_PINMUX_A      = $4155 ; pin-mux control for port A / LCD / UART (dump)
VT_PINMUX_B      = $4156 ; pin-mux control for port B (b2-5 TF SD/I2C; observed on hw)
VT_PINMUX_C      = $4157 ; pin-mux control for port C / LCD D0-D4 (dump)
VT_PINMUX_D      = $4158 ; pin-mux control for port D ($00 GPIO; dump, R1)
VT_PINMUX_P5     = $4159 ; pin-mux control for port P5 (R14)
VT_PINMUX_E      = $415A ; pin-mux control for port E / LCD D5-D10 (dump)
VT_PINMUX_F      = $415B ; pin-mux control for port F / LCD D11-D14 / TF SD (observed on hw)
VT_PERIPH_MUX    = $415E ; peripheral mux/DMA control (b0 I2C, b2 DMA, b4 SD; observed on hw)
VT_GPIO_P5_DIR   = $41E0 ; GPIO port P5 direction (R14, R18, R22, R23)
VT_GPIO_P5_PULL  = $41E1 ; GPIO port P5 pull/mode control (R14, R18, R22, R23)
VT_GPIO_P5_LATCH = $41E2 ; GPIO port P5 output latch (R14, R18, R22, R23)
VT_GPIO_P5_PIN   = $41E3 ; GPIO port P5 pins (R14, R18, R22, R23)
VT_GPIO_E_DIR    = $41E4 ; GPIO port E direction (LCD D5-D10; dump)
VT_GPIO_E_PULL   = $41E5 ; GPIO port E pull/mode control (dump)
VT_GPIO_E_LATCH  = $41E6 ; GPIO port E output latch (dump, R14)
VT_GPIO_E_PIN    = $41E7 ; GPIO port E pins (b2-4 D5-D7, b5-7 D8-D10; dump)
VT_GPIO_F_DIR    = $41E8 ; GPIO port F direction (LCD D11-D14, b4-5 TF SD; observed on hw)
VT_GPIO_F_PULL   = $41E9 ; GPIO port F pull/mode control (R14, R21)
VT_GPIO_F_LATCH  = $41EA ; GPIO port F output latch (dump, R14)
VT_GPIO_F_PIN    = $41EB ; GPIO port F pins (bits 0-3 LCD D11-D14; observed on hw)

; --- Port A ($4144/$4147) LCD 8080 control signals (docs/boards/a6plus/panel.md) ---
VT_LCD_RESET = %00000010 ; bit 1: LCD RESET#
VT_LCD_D15   = %00010000 ; bit 4: LCD D15
VT_LCD_WR    = %00100000 ; bit 5: LCD WR#
VT_LCD_CS    = %01000000 ; bit 6: LCD CS#

; --- Port B ($4148/$414B/$4156) LCD D/C, TF slot SD/I2C, and anti-clone I2C ---
VT_LCD_DC     = %00000010                     ; bit 1: LCD D/C
VT_PB_I2C_HW  = %00001100                     ; bits 2-3: TF-slot hardware I2C ($4180-$4185)
VT_PB_SD_MASK = %00111100                     ; bits 2-5: TF-slot SD/MMC signals
VT_PB_I2C_SDA = %01000000                     ; bit 6: bit-banged I2C $E0/$E1 SDA
VT_PB_I2C_SCL = %10000000                     ; bit 7: bit-banged I2C $E0/$E1 SCL
VT_PB_I2C_SW  = VT_PB_I2C_SCL | VT_PB_I2C_SDA ; bits 6-7

; --- Port F ($41E8/$41EB/$415B) TF-slot SD/MMC signals ---
VT_PF_SD_MASK = %00110000 ; bits 4-5: TF-slot SD/MMC signals

; --- VT_GPIO_D_PIN ($4153) ---
VT_PD_AV_DET = %00000001 ; bit 0: analog AV-out jack detect

; --- VT_PERIPH_MUX ($415E) ---
VT_MUX_I2C_HW = %00000001 ; bit 0: route Port B bits 2-3 to hardware I2C
VT_MUX_DMA_EN = %00000100 ; bit 2: enable SD/WRAM DMA path (observed)
VT_MUX_SD_EN  = %00010000 ; bit 4: route TF pins to SD/MMC controller
VT_MUX_BIT6   = %01000000 ; bit 6: cleared during bit-banged I2C $E0/$E1

.endif
