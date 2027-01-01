; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __SPU_HW_INC__
__SPU_HW_INC__ = 1

; ===== hwref/regs/spu.toml =====
; VT369 sound CPU (vt3xx_spu) MMIO bits and ADPCM slot offsets.
; Every 16-bit port below puts its HIGH byte at the lower address.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

; --- Registers ---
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

; --- SPU_TMR_CTRL ($2102) ---
SPU_TMR_EN     = %00000001 ; $2102 bit 0: enable sample timer
SPU_TMR_IRQ_EN = %00000010 ; $2102 bit 1: assert SPU 6502 IRQ on expiry

; --- SPU_ADPCM_ADDR_HI ($2400) ---
; SPU RAM is 8 KiB ($0000-$1FFF), so bits 4-0 pick the RAM page ($18 = $1800-$18FF).
; Bit 7 = 1 ($98) decodes ADPCM on silicon; 0 ($18) left ADPCM slot untouched and returned 0.
; Bits 6-5 are unknown (SROM_SYN_PAGE is ORed into $2400). R1/R14 mask with &$1FFF.
SPU_ADPCM_DEC_EN   = %10000000 ; bit 7: 1 = ADPCM decoder ($98), 0 = synth path ($18)
SPU_ADPCM_PAGE_MSK = %00011111 ; bits 4-0: 256-byte SPU RAM page ($00-$1F)

; --- ADPCM decoder 8-byte RAM slot offsets (R14) ---
; A frame is one lead byte and 24 data bytes (48 nibbles, low first); lead $FF ends a sample.
; With s = step from the R14 table, p1 = last output and p2 = the one before:
; filter 0 = s, 1 = s + p1, 2 = s + 2*p1 - p2, 3 = s + p1 - p2/2 (8-bit wrap).
; The result is output * volume in R14; the console returned twice that ($0700 for 14, $40).
SPU_ADPCM_ST_LEAD = 0 ; b3-0 step, b5-4 filter, b7/b6 step +2/-1 from nibble 24
SPU_ADPCM_ST_DATA = 1 ; current data byte (2 nibbles)
SPU_ADPCM_ST_VOL  = 2 ; volume (bits 6-0)
SPU_ADPCM_ST_PREV = 3 ; output before last (signed 8-bit)
SPU_ADPCM_ST_LAST = 4 ; last output (signed 8-bit)
SPU_ADPCM_ST_POS  = 5 ; nibble position 0-47; decoder increments it

; ===== hwref/memory.toml =====

; --- SPU address space ---
SPU_PRIV_RAM       = $0000 ; 6 KiB private RAM: zero page, stack, buffers
SPU_PRIV_RAM_END   = $17FF ; end of SPU_PRIV_RAM
SPU_SHARED_RAM     = $1800 ; 2 KiB RAM shared with the main CPU
SPU_SHARED_RAM_END = $1FFF ; end of SPU_SHARED_RAM
SPU_REGS           = $2100 ; timer, summer, decoder, DAC and DSP registers
SPU_REGS_END       = $2832 ; end of SPU_REGS
SPU_ROM            = $4000 ; 2 KiB on-die SPU ROM
SPU_ROM_END        = $47FF ; end of SPU_ROM
SPU_VEC_NMI        = $FFFA ; NMI vector, read from VT_SPU_VEC_NMI
SPU_VEC_NMI_END    = $FFFB ; end of SPU_VEC_NMI
SPU_VEC_RESET      = $FFFC ; RESET vector, read from VT_SPU_VEC_RESET
SPU_VEC_RESET_END  = $FFFD ; end of SPU_VEC_RESET
SPU_VEC_IRQ        = $FFFE ; timer IRQ vector, read from VT_SPU_VEC_IRQ
SPU_VEC_IRQ_END    = $FFFF ; end of SPU_VEC_IRQ

; ===== hwref/spu_isa.toml =====
; Assemble with ca65 --cpu 6502. Never use 65C02: its phx, phy, plx and
; ply have other opcodes, and the SPU uses $5A and $7A for the data bank.

; R1 and R14 decode $80 as a 2-byte NOP; the console branches.
.macro spu_bra target           ; $80: branch always
        .assert (target) - (* + 2) >= -128 && (target) - (* + 2) <= 127, error, "spu_bra out of range"
        .byte   $80
        .byte   <((target) - (* + 1)) ; a label here would end the @label scope
.endmacro

.macro spu_phx                  ; $C2: push X onto stack
        .byte   $C2
.endmacro

.macro spu_phy                  ; $D2: push Y onto stack
        .byte   $D2
.endmacro

; R1 swaps $34 and $3C. R14 matches the stock ROM, whose IRQ handler pushes
; A, $C2, $D2 and pulls $3C, $34, A, so $3C must undo $D2 (phy).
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

.macro spu_adcx addr            ; $62: X = X + mem[addr] + C (N, V, Z, C)
        .byte   $62
        .word   addr
.endmacro

.macro spu_ldabank_idy zp       ; $A7: A = extdata[(databank<<16) | ((zp)+Y)]
        .assert (zp) >= 0 && (zp) <= $FF, error, "spu_ldabank_idy requires ZP pointer"
        .byte   $A7, <(zp)
.endmacro

; R14 only: a plain 6502 opcode in R1.
.macro spu_ldabank_aby addr     ; $B7: A = extdata[((databank<<16) | addr) + Y]
        .byte   $B7
        .word   addr
.endmacro

; Past a 64 KiB bank end, the console and R1 carry into the next bank; R14 wraps ($B7/$BF).
.macro spu_ldabank_abx addr     ; $BF: A = extdata[((databank<<16) | addr) + X]
        .byte   $BF
        .word   addr
.endmacro

.endif
