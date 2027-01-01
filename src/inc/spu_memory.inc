; Generated from hwref/memory.toml by tools/hwref.py — do not edit.
; VT369 address space as the SPU sees it.

.ifndef __SPU_MEMORY_INC__
__SPU_MEMORY_INC__ = 1

; --- SPU regions ---
SPU_PRIV_RAM       = $0000 ; 6 KiB private RAM: zero page, stack, buffers
SPU_PRIV_RAM_END   = $17FF ; last byte of SPU_PRIV_RAM
SPU_SHARED_RAM     = $1800 ; 2 KiB RAM shared with the main CPU
SPU_SHARED_RAM_END = $1FFF ; last byte of SPU_SHARED_RAM
SPU_REGS           = $2100 ; timer, summer, decoder, DAC and DSP registers
SPU_REGS_END       = $2832 ; last byte of SPU_REGS
SPU_ROM            = $4000 ; 2 KiB on-die SPU ROM
SPU_ROM_END        = $47FF ; last byte of SPU_ROM
SPU_VEC_NMI        = $FFFA ; NMI vector, read from VT_SPU_VEC_NMI
SPU_VEC_NMI_END    = $FFFB ; last byte of SPU_VEC_NMI
SPU_VEC_RESET      = $FFFC ; RESET vector, read from VT_SPU_VEC_RESET
SPU_VEC_RESET_END  = $FFFD ; last byte of SPU_VEC_RESET
SPU_VEC_IRQ        = $FFFE ; timer IRQ vector, read from VT_SPU_VEC_IRQ
SPU_VEC_IRQ_END    = $FFFF ; last byte of SPU_VEC_IRQ

.endif
