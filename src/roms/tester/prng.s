; Pseudo-random bytes for memory tests: a 16-bit Galois shift register that repeats
; after 65,535 calls. Unlike a pattern made of address bits, it also shows swapped
; address lines. prng returns the next byte in A and uses Y; prng_state must not be 0.
;
; galois16o from https://github.com/bbbradsmith/prng_6502 by Brad Smith, whose README
; lets anyone use, reuse and modify the code for any purpose.

.exportzp prng_state
.export prng

.segment "ZEROPAGE"
prng_state:     .res 2          ; the register, low byte first

.segment "CODE"

.proc prng
    lda     prng_state+1
    tay                     ; the high byte, for the low byte's half
    lsr                     ; the high byte's half: $39 >> 1 = %11100
    lsr
    lsr
    sta     prng_state+1
    lsr
    eor     prng_state+1
    lsr
    eor     prng_state+1
    eor     prng_state
    sta     prng_state+1
    tya                     ; the low byte's half: $39 = %111001
    sta     prng_state
    asl
    eor     prng_state
    asl
    eor     prng_state
    asl
    asl
    asl
    eor     prng_state
    sta     prng_state
    rts
.endproc
