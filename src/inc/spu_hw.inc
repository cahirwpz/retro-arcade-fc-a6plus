; VT369 sound CPU (:soc:soundcpu) memory map and SPU-only MMIO peripherals.
; For SPU-side assembly only (do not include from main-CPU code; main-CPU
; shared RAM and mailbox equates live in vt_spu.inc).
; See docs/spu.md for bus isolation, timer IRQ flow, and evidence notes.
; Facts citing only R1/R14 are emulator models, unconfirmed on the console.

.include "regs/spu.inc"

; --- SPU memory regions & vector window (21.48 MHz in R1, 10.74 MHz in R14) ---
; R14 allocates 6 KiB of private RAM, but its author notes 2 KiB is also possible.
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

; --- Sample timer control bits (R1, live SPU ROM) ---
SPU_TMR_EN        = %00000001   ; $2102 bit 0: enable sample timer
SPU_TMR_IRQ_EN    = %00000010   ; $2102 bit 1: assert SPU 6502 IRQ on expiry

; Decoder state in SPU RAM, one 8-byte slot per channel (R14). A frame is one
; lead byte and 24 data bytes (48 nibbles, low first); lead $FF ends a sample.
; With s = step from the R14 table, p1 = last output and p2 = the one before:
; filter 0 = s, 1 = s + p1, 2 = s + 2*p1 - p2, 3 = s + p1 - p2/2 (8-bit wrap).
; The result is output * volume (signed, 15 bits).
SPU_ADPCM_ST_LEAD = 0           ; b3-0 step, b5-4 filter, b7/b6 step +2/-1 from nibble 24
SPU_ADPCM_ST_DATA = 1           ; current data byte (2 nibbles)
SPU_ADPCM_ST_VOL  = 2           ; volume (bits 6-0)
SPU_ADPCM_ST_PREV = 3           ; output before last (signed 8-bit)
SPU_ADPCM_ST_LAST = 4           ; last output (signed 8-bit)
SPU_ADPCM_ST_POS  = 5           ; nibble position 0-47; decoder increments it

; --- VT3xx SPU custom instruction macros (assemble with ca65 --cpu 6502) ---
; Do NOT use --cpu 65C02: VT3xx SPU remaps phx/phy/plx/ply to $C2/$D2/$34/$3C,
; while 65C02 $5A/$7A are vtsetdbk/vtgetdbk (R1, observed in live SPU ROM).
; R1 swaps plx/ply. R14 matches the live ROM ISR, which pushes A,$C2,$D2 and
; pulls $3C,$34,A, so $3C must undo $D2 (phy).

; $80 is BRA in the live ROM: all three uses end at srom_release ($4378). R1 and
; R14 decode a 2-byte NOP, which happens to reach the same code there.
.macro spu_bra target           ; $80 rel: branch always (inferred, untested)
        .assert (target) - (* + 2) >= -128 && (target) - (* + 2) <= 127, error, "spu_bra out of range"
        .byte   $80
        .byte   <((target) - (* + 1)) ; no label here: it would end the @label scope
.endmacro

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

; Past a 64 KiB bank end, R1 carries into the next bank and R14 wraps ($B7/$BF).
.macro spu_ldabank_aby addr     ; $B7 lo hi: A = extdata[((databank<<16) | addr) + Y]
        .byte   $B7             ; R14 only: a plain 6502 opcode in R1
        .word   addr
.endmacro

.macro spu_ldabank_abx addr     ; $BF lo hi: A = extdata[((databank<<16) | addr) + X]
        .byte   $BF
        .word   addr
.endmacro
