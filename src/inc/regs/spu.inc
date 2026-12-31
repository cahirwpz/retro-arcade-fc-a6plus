; VT369 sound CPU (vt3xx_spu) MMIO addresses, visible to the SPU only.
; Dual-compatible with ca65 .include and da65 ASMINC; include through
; ../spu_hw.inc, which holds the bits, memory map and opcode macros.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- Sample timer & IRQ ($2100-$2103; R1, live SPU ROM) ---
; Reload is negative: the timer expires after 65536 - reload clocks (R14; the
; live ROM divides the value by 4 with two sec/ror shifts to run 4x faster).
SPU_TMR_LO        = $2100       ; 16-bit sample timer reload low
SPU_TMR_HI        = $2101       ; 16-bit sample timer reload high
SPU_TMR_CTRL      = $2102       ; timer control (b0 enable, b1 IRQ enable)
SPU_TMR_ACK       = $2103       ; write to acknowledge/clear timer IRQ

; --- GPIO port B seen from the SPU ($2114-$2117; R14 only, unconfirmed) ---
SPU_GPIO_B_DIR    = $2114       ; main-CPU VT_GPIO_B_DIR ($4148)
SPU_GPIO_B_PULL   = $2115       ; main-CPU port B pull/mode ($4149)
SPU_GPIO_B_LATCH  = $2116       ; main-CPU VT_GPIO_B_LATCH ($414A)
SPU_GPIO_B_PIN    = $2117       ; main-CPU VT_GPIO_B_PIN ($414B)

; Every 16-bit port below puts its HIGH byte at the lower address: the live ROM
; writes page $18/$98 to $2205/$2400 and copies $2210 (sign byte) to $2800.
; --- Hardware 16-bit channel summer ($2204-$22B6; R1, live SPU ROM) ---
; Adds four signed little-endian words from SPU RAM (address & $1FFF; R1, R14).
; The live ROM doubles the result in place with ROL, so $2210/$2211 are writable.
SPU_ADD_CFG0      = $2204       ; adder config/init 0 (written $00 on reset)
SPU_ADD_ADDR_HI   = $2205       ; adder input parameter address high
SPU_ADD_ADDR_LO   = $2206       ; adder input parameter address low (write starts sum)
SPU_ADD_CFG1      = $2207       ; adder config/init 1 (written $00 on reset)
SPU_ADD_RES_HI    = $2210       ; signed 16-bit summer output high (R/W; R in R14)
SPU_ADD_RES_LO    = $2211       ; signed 16-bit summer output low (R/W; R in R14)
SPU_ADD_TRIG0     = $2288       ; post-address write strobe / delay 0 (R1)
SPU_ADD_TRIG1     = $22B6       ; post-address write strobe / delay 1 (R1)

; --- VT369 ADPCM & synth decoder ($2400-$2404; R1, live SPU ROM) ---
; The live ROM uses page $98 for ADPCM and $18 ORed with a mailbox byte for synth
; voices, so high address bits probably select the decoder. R1/R14 ignore them.
SPU_ADPCM_ADDR_HI = $2400       ; ADPCM state/data address high
SPU_ADPCM_ADDR_LO = $2401       ; ADPCM state/data address low (write starts decode)
SPU_ADPCM_RES_HI  = $2402       ; decoded 16-bit sample high (R)
SPU_ADPCM_RES_LO  = $2403       ; decoded 16-bit sample low (R)
SPU_ADPCM_STAT    = $2404       ; decoder busy status (R; live ROM polls until zero)

; --- Dual 16-bit signed R-2R stereo DACs & DSP ($2800-$2832; R1, live ROM) ---
SPU_DAC0_HI       = $2800       ; stereo DAC channel 0 high (16-bit signed)
SPU_DAC0_LO       = $2801       ; stereo DAC channel 0 low (write latches sample, R1)
SPU_DAC1_HI       = $2802       ; stereo DAC channel 1 high (16-bit signed)
SPU_DAC1_LO       = $2803       ; stereo DAC channel 1 low (write latches sample, R1)
SPU_DSP_BASE      = $2810       ; extended filter/DSP block ($2810-$2832, 35 bytes)
