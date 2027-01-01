; Generated from hwref/regs/vt_gpio.toml by tools/hwref.py — do not edit.
; VT36x GPIO Ports A-F and pin-mux register addresses and bit definitions.
; Logical LCD assignments live in docs/boards/a6plus/panel.md.

.ifndef __VT_GPIO_INC__
__VT_GPIO_INC__ = 1

.include "regs/vt_gpio.inc"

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
