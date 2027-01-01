; Generated from hwref/spu_isa.toml by tools/hwref.py — do not edit.
; Macros for the instructions that the VT369 SPU adds to the 6502.
; Assemble with ca65 --cpu 6502. Never use 65C02: its phx, phy, plx and ply
; have other opcodes, and the SPU uses $5A and $7A for the data bank.

.ifndef __SPU_ISA_INC__
__SPU_ISA_INC__ = 1

; R1 and R14 decode $80 as a 2-byte NOP; the console branches.
.macro spu_bra target           ; $80 target: branch always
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

.macro spu_adcx addr            ; $62 lo hi: X = X + mem[addr] + C (N, V, Z, C)
        .byte   $62
        .word   addr
.endmacro

.macro spu_ldabank_idy zp       ; $A7 zp: A = extdata[(databank<<16) | ((zp)+Y)]
        .assert (zp) >= 0 && (zp) <= $FF, error, "spu_ldabank_idy requires ZP pointer"
        .byte   $A7, <(zp)
.endmacro

; R14 only: a plain 6502 opcode in R1.
.macro spu_ldabank_aby addr     ; $B7 lo hi: A = extdata[((databank<<16) | addr) + Y]
        .byte   $B7
        .word   addr
.endmacro

; Past a 64 KiB bank end, R1 carries into the next bank and R14 wraps ($B7/$BF).
.macro spu_ldabank_abx addr     ; $BF lo hi: A = extdata[((databank<<16) | addr) + X]
        .byte   $BF
        .word   addr
.endmacro

.endif
