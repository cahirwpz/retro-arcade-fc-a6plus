; VT369 sound CPU (vt3xx_spu) MMIO addresses, visible to the SPU only.
; Dual-compatible with ca65 .include and da65 ASMINC; include through
; ../spu_hw.inc, which holds the bits, memory map and opcode macros.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.
; "Console" marks tester results from 2026-12-31 (src/roms/tester, tests 8-9).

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
; Sums signed little-endian words from SPU RAM (address & $1FFF; R1, R14). Writing
; $2206 clears the sum; each write to $2288/$22B6 then adds the next word (console:
; 0, 2 and 4 writes added 0, 2 and 4 words). R1/R14 add four words at once.
; The live ROM doubles the result in place with ROL, so $2210/$2211 are writable.
SPU_ADD_CFG0      = $2204       ; adder config/init 0 (written $00 on reset)
SPU_ADD_ADDR_HI   = $2205       ; adder input parameter address high
SPU_ADD_ADDR_LO   = $2206       ; adder input parameter address low (write clears the sum)
SPU_ADD_CFG1      = $2207       ; adder config/init 1 (written $00 on reset)
SPU_ADD_RES_HI    = $2210       ; signed 16-bit summer output high (R/W; R in R14)
SPU_ADD_RES_LO    = $2211       ; signed 16-bit summer output low (R/W; R in R14)
SPU_ADD_TRIG0     = $2288       ; write adds the next word (console; first strobe in the ROM)
SPU_ADD_TRIG1     = $22B6       ; write adds the next word (console; later strobes in the ROM)

; --- VT369 ADPCM & synth decoder ($2400-$2404; R1, live SPU ROM) ---
; SPU RAM is 8 KiB ($0000-$1FFF), so $2400 bits 4-0 pick the RAM page ($18 =
; $1800-$18FF). Bit 7 selects the decoder on silicon: 1 ($98) decodes ADPCM,
; while 0 ($18) left an ADPCM slot untouched and returned zero. Bits 6-5 are
; unknown (SROM_SYN_PAGE is ORed into $2400). R1/R14 mask with &$1FFF.
SPU_ADPCM_ADDR_HI = $2400       ; decoder select (b7, b6-5 unknown) | SPU RAM page (b4-0)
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
