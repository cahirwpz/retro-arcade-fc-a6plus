; VT369 sound CPU (:soc:soundcpu) memory map and SPU-only MMIO peripherals.
; For SPU-side assembly only (do not include from main-CPU code; main-CPU
; shared RAM and mailbox equates live in vt_spu.inc).
; See docs/spu.md for bus isolation, timer IRQ flow, and evidence notes.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- SPU memory regions & vector window (21.48 MHz in R1, 10.74 MHz in R14) ---
; Isolated from main-CPU RAM, WRAM, PPU, NES APU, UART, and SD/SPI.
SPU_PRIV_RAM      = $0000       ; private SPU RAM start (6 KiB R1, R14; 2 KiB R3)
SPU_PRIV_RAM_END  = $17FF       ; private SPU RAM end (R1, R14; $07FF in R3)
SPU_SHARED_RAM    = $1800       ; 2 KiB shared RAM start (<-> main CPU $4800)
SPU_SHARED_END    = $1FFF       ; 2 KiB shared RAM end (<-> main CPU $4FFF)
SPU_ROM_BASE      = $4000       ; 2 KiB on-die SPU ROM start (live dump)
SPU_ROM_END       = $47FF       ; 2 KiB on-die SPU ROM end (live dump)
SPU_VEC_NMI       = $FFFA       ; NMI vector (reads shared RAM $1FFA-$1FFB, R1)
SPU_VEC_RESET     = $FFFC       ; RESET vector (reads shared RAM $1FFC-$1FFD, R1)
SPU_VEC_IRQ       = $FFFE       ; timer IRQ vector (reads shared RAM $1FF8-$1FF9, R1)

; --- Sample timer & IRQ ($2100-$2103; R1, live SPU ROM) ---
; Reload is negative: the timer expires after 65536 - reload clocks (R14; the
; live ROM doubles its rate with sec/ror, which halves a negative value).
SPU_TMR_LO        = $2100       ; 16-bit sample timer reload low
SPU_TMR_HI        = $2101       ; 16-bit sample timer reload high
SPU_TMR_CTRL      = $2102       ; timer control (b0 enable, b1 IRQ enable)
SPU_TMR_ACK       = $2103       ; write to acknowledge/clear timer IRQ

SPU_TMR_EN        = %00000001   ; $2102 bit 0: enable sample timer
SPU_TMR_IRQ_EN    = %00000010   ; $2102 bit 1: assert SPU 6502 IRQ on expiry

; --- GPIO port B seen from the SPU ($2114-$2117; R14 only, unconfirmed) ---
SPU_GPIO_B_DIR    = $2114       ; main-CPU VT_GPIO_B_DIR ($4148)
SPU_GPIO_B_PULL   = $2115       ; main-CPU port B pull/mode ($4149)
SPU_GPIO_B_LATCH  = $2116       ; main-CPU VT_GPIO_B_LATCH ($414A)
SPU_GPIO_B_PIN    = $2117       ; main-CPU VT_GPIO_B_PIN ($414B)

; Every 16-bit port below puts its HIGH byte at the lower address: the live ROM
; writes page $18/$98 to $2205/$2400 and copies $2210 (sign byte) to $2800.
; --- Hardware 16-bit channel summer ($2204-$22B6; R1, live SPU ROM) ---
; Adds four signed little-endian words from SPU RAM (address & $1FFF; R1, R14).
SPU_ADD_CFG0      = $2204       ; adder config/init 0 (written $00 on reset)
SPU_ADD_ADDR_HI   = $2205       ; adder input parameter address high
SPU_ADD_ADDR_LO   = $2206       ; adder input parameter address low (write starts sum)
SPU_ADD_CFG1      = $2207       ; adder config/init 1 (written $00 on reset)
SPU_ADD_RES_HI    = $2210       ; signed 16-bit summer output high (R/W in R1; R in R14)
SPU_ADD_RES_LO    = $2211       ; signed 16-bit summer output low (R/W in R1; R in R14)
SPU_ADD_TRIG0     = $2288       ; post-address write strobe / delay 0 (R1)
SPU_ADD_TRIG1     = $22B6       ; post-address write strobe / delay 1 (R1)

; --- VT369 ADPCM & envelope-synth decoder ($2400-$2404; R1, live SPU ROM) ---
SPU_ADPCM_ADDR_HI = $2400       ; ADPCM state/data address high
SPU_ADPCM_ADDR_LO = $2401       ; ADPCM state/data address low (write starts decode)
SPU_ADPCM_RES_HI  = $2402       ; decoded 16-bit sample high (R)
SPU_ADPCM_RES_LO  = $2403       ; decoded 16-bit sample low (R)
SPU_ADPCM_STAT    = $2404       ; decoder busy status (R; live ROM polls until zero)

; Decoder state in SPU RAM, one 8-byte slot per channel (R14). A frame is one
; lead byte and 24 data bytes (48 nibbles, low first); lead $FF ends a sample.
SPU_ADPCM_ST_LEAD = 0           ; b3-0 step, b5-4 filter, b7-6 second-half step change
SPU_ADPCM_ST_DATA = 1           ; current data byte (2 nibbles)
SPU_ADPCM_ST_VOL  = 2           ; volume (bits 6-0)
SPU_ADPCM_ST_PREV = 3           ; output before last (signed 8-bit)
SPU_ADPCM_ST_LAST = 4           ; last output (signed 8-bit)
SPU_ADPCM_ST_POS  = 5           ; nibble position 0-47; decoder increments it

; --- Dual 16-bit signed R-2R stereo DACs & DSP ($2800-$2832; R1, live ROM) ---
SPU_DAC0_HI       = $2800       ; stereo DAC channel 0 high (16-bit signed)
SPU_DAC0_LO       = $2801       ; stereo DAC channel 0 low (write latches sample, R1)
SPU_DAC1_HI       = $2802       ; stereo DAC channel 1 high (16-bit signed)
SPU_DAC1_LO       = $2803       ; stereo DAC channel 1 low (write latches sample, R1)
SPU_DSP_BASE      = $2810       ; extended filter/DSP block ($2810-$2832, 35 bytes)

; --- VT3xx SPU custom instruction macros (assemble with ca65 --cpu 6502) ---
; Do NOT use --cpu 65C02: VT3xx SPU remaps phx/phy/plx/ply to $C2/$D2/$34/$3C,
; while 65C02 $5A/$7A are vtsetdbk/vtgetdbk (R1, observed in live SPU ROM).
; R1 swaps plx/ply. R14 matches the live ROM ISR, which pushes A,$C2,$D2 and
; pulls $3C,$34,A, so $3C must undo $D2 (phy).

.macro spu_phx                  ; $C2: push X onto stack
        .byte   $C2
.endmacro

.macro spu_phy                  ; $D2: push Y onto stack
        .byte   $D2
.endmacro

.macro spu_plx                  ; $34: pull X from stack
        .byte   $34
.endmacro

.macro spu_ply                  ; $3C: pull Y from stack
        .byte   $3C
.endmacro

.macro spu_setdbk               ; $5A: databank = A (24-bit extdata bank)
        .byte   $5A
.endmacro

.macro spu_getdbk               ; $7A: A = databank
        .byte   $7A
.endmacro

.macro spu_adcx addr            ; $62 lo hi: X = X + mem[addr] + C (N, V, Z, C)
        .byte   $62
        .word   addr
.endmacro

.macro spu_ldabank_idy zp       ; $A7 zp: A = extdata[(databank<<16) | ((zp)+Y)]
        .assert (zp) >= 0 && (zp) <= $FF, error, "spu_ldabank_idy requires ZP pointer"
        .byte   $A7, <(zp)
.endmacro

.macro spu_ldabank_aby addr     ; $B7 lo hi: A = extdata[((databank<<16) | addr) + Y]
        .byte   $B7             ; R14 only: a plain 6502 opcode in R1
        .word   addr
.endmacro

.macro spu_ldabank_abx addr     ; $BF lo hi: A = extdata[((databank<<16) | addr) + X]
        .byte   $BF
        .word   addr
.endmacro
