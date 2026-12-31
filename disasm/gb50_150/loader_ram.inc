; GB-50 Retro Station Pocket System (gb50_150) loader RAM equates.
; Every equate carries an inline ";" comment (required by pinned da65 ASMINC).

GB50_PPUCTRL_SHAD = $001C ; PPUCTRL shadow cleared by ldr_reset (bank_47)
GB50_PPUMASK_SHAD = $001D ; PPUMASK shadow cleared by ldr_reset (bank_47)
GB50_NMI_JMP      = $0100 ; 3-byte NMI trampoline copied from ldr_vec_trampolines
GB50_IRQ_JMP      = $0103 ; 3-byte IRQ trampoline copied from ldr_vec_trampolines
