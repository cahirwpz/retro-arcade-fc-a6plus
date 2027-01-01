; VT369 sound CPU (:soc:soundcpu) memory map, SPU-only MMIO, and opcode macros.
; For SPU-side assembly only (do not include from main-CPU code; main-CPU
; shared RAM and mailbox equates live in vt_spu.inc).
; Everything included here is generated from hwref/.
; See docs/spu.md for bus isolation, timer IRQ flow, and evidence notes.

.include "spu_defs.inc"
.include "spu_memory.inc"
.include "spu_isa.inc"
