; Generated from hwref/ by tools/hwref.py; do not edit.

.ifndef __VT_ALU_INC__
__VT_ALU_INC__ = 1

; ===== hwref/regs/vt_alu.toml =====
; VT369 memory-mapped 16x16 multiplier and 32/16 divider registers ($4130-$4138).
; See docs/cpu.md for operand layouts and live-hardware verification.

; --- Registers ---
VT_ALU_OP0    = $4130 ; VT369 ALU multiplicand/dividend byte 0 (W), result byte 0 (R) (R1, R14)
VT_ALU_OP1    = $4131 ; VT369 ALU multiplicand/dividend byte 1 (W), result byte 1 (R) (R1, R14)
VT_ALU_OP2    = $4132 ; VT369 ALU dividend byte 2 (W; ignored by mul), result byte 2 (R) (R1, R14)
VT_ALU_OP3    = $4133 ; VT369 ALU dividend byte 3 (W; ignored by mul), result byte 3 (R) (R1, R14)
VT_ALU_MUL_LO = $4134 ; VT369 ALU 16-bit multiplier low / remainder low (R1, R14)
VT_ALU_MUL_HI = $4135 ; VT369 ALU 16-bit multiplier hi (W triggers 16x16 mul) / rem hi (R1, R14)
VT_ALU_DIV_LO = $4136 ; VT369 ALU 16-bit divisor low (W) / nonzero while busy (R; R14, always 0 in R1)
VT_ALU_DIV_HI = $4137 ; VT369 ALU 16-bit divisor hi (W triggers 32/16 div; no-op if divisor is 0) (R1, R14)
VT_ALU_RESULT = $4138 ; read mirror of $4130-$4135, 6 bytes (R1, R14)

.endif
