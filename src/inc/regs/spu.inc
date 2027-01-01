; Generated from hwref/regs/spu.toml by tools/hwref.py — do not edit.
; Shared by da65 (ASMINC) and ca65; keep an inline ';' comment on every equate.
; VT369 sound CPU (vt3xx_spu) MMIO addresses, visible to the SPU only.
; Include through ../spu_hw.inc, which adds the bits, memory map and opcode macros.
; Every 16-bit port below puts its HIGH byte at the lower address.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

SPU_TMR_LO        = $2100 ; 16-bit sample timer reload low (65536 - N clocks at 10.74 MHz; R1, R14)
SPU_TMR_HI        = $2101 ; 16-bit sample timer reload high
SPU_TMR_CTRL      = $2102 ; timer control (b0 enable, b1 IRQ enable)
SPU_TMR_ACK       = $2103 ; write to acknowledge/clear timer IRQ
SPU_GPIO_B_DIR    = $2114 ; main-CPU VT_GPIO_B_DIR ($4148; R14 only, unconfirmed)
SPU_GPIO_B_PULL   = $2115 ; main-CPU port B pull/mode ($4149; R14 only, unconfirmed)
SPU_GPIO_B_LATCH  = $2116 ; main-CPU VT_GPIO_B_LATCH ($414A; R14 only, unconfirmed)
SPU_GPIO_B_PIN    = $2117 ; main-CPU VT_GPIO_B_PIN ($414B; R14 only, unconfirmed)
SPU_ADD_CFG0      = $2204 ; adder config/init 0 (written $00 on reset)
SPU_ADD_ADDR_HI   = $2205 ; adder input parameter address high (8 KiB SPU RAM; R1, R14)
SPU_ADD_ADDR_LO   = $2206 ; adder input parameter address low (write clears the sum)
SPU_ADD_CFG1      = $2207 ; adder config/init 1 (written $00 on reset)
SPU_ADD_RES_HI    = $2210 ; signed 16-bit summer output high (R/W on hw; R in R14)
SPU_ADD_RES_LO    = $2211 ; signed 16-bit summer output low (R/W on hw; R in R14)
SPU_ADD_TRIG0     = $2288 ; write adds the next word (console; first strobe in the ROM)
SPU_ADD_TRIG1     = $22B6 ; write adds the next word (console; later strobes in the ROM)
SPU_ADPCM_ADDR_HI = $2400 ; decoder select (b7, b6-5 unknown) | SPU RAM page (b4-0)
SPU_ADPCM_ADDR_LO = $2401 ; ADPCM state/data address low (write starts decode)
SPU_ADPCM_RES_HI  = $2402 ; decoded 16-bit sample high (R)
SPU_ADPCM_RES_LO  = $2403 ; decoded 16-bit sample low (R)
SPU_ADPCM_STAT    = $2404 ; decoder busy status (R; live ROM polls until zero)
SPU_DAC0_HI       = $2800 ; stereo DAC channel 0 high (16-bit signed)
SPU_DAC0_LO       = $2801 ; stereo DAC channel 0 low (write latches sample in R1; R19 also writes low first)
SPU_DAC1_HI       = $2802 ; stereo DAC channel 1 high (16-bit signed)
SPU_DAC1_LO       = $2803 ; stereo DAC channel 1 low (same as channel 0)
SPU_DSP_BASE      = $2810 ; extended filter/DSP block ($2810-$2832, 35 bytes; SPU ROM only)
