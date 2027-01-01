; VT369 sound CPU (:soc:soundcpu) memory map, SPU-only MMIO, and opcode macros.
; For SPU-side assembly only (do not include from main-CPU code; main-CPU
; shared RAM and mailbox equates live in vt_spu.inc).
; Equates are generated from hwref/regs/spu.toml and hwref/memory.toml.
; See docs/spu.md for bus isolation, timer IRQ flow, and evidence notes.

.include "spu_defs.inc"
.include "spu_memory.inc"

; --- VT3xx SPU custom instruction macros (assemble with ca65 --cpu 6502) ---
; Do NOT use --cpu 65C02: VT3xx SPU remaps phx/phy/plx/ply to $C2/$D2/$34/$3C,
; while 65C02 $5A/$7A are vtsetdbk/vtgetdbk (R1, observed in live SPU ROM).
; R1 swaps plx/ply. R14 matches the live ROM ISR, which pushes A,$C2,$D2 and
; pulls $3C,$34,A, so $3C must undo $D2 (phy).

; R1 and R14 decode $80 as a 2-byte NOP; test 9 confirmed BRA on the console.
.macro spu_bra target           ; $80 rel: branch always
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
