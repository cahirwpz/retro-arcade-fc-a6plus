; Main-CPU view of the VT369 sound CPU (vt3xx_spu): shared RAM ($4800-$4FFF),
; reset control ($4162), and stock 2 KiB SPU ROM software mailbox ($4860-$48CF).
; SPU-side memory regions and $2100-$2832 MMIO live separately in spu_hw.inc.
; See docs/spu.md for bus isolation, IRQ flow, and evidence notes.

; --- Main-CPU shared SPU RAM window ($4800-$4FFF <-> SPU $1800-$1FFF) ---
VT_SPU_RAM        = $4800       ; 2 KiB shared SPU RAM base on main CPU (R1, R3)
VT_SPU_RAM_END    = $4FFF       ; end of shared SPU RAM window on main CPU
VT_SPU_VEC_IRQ    = $4FF8       ; shared RAM slot read by SPU $FFFE-$FFFF (R1)
VT_SPU_VEC_NMI    = $4FFA       ; shared RAM slot read by SPU $FFFA-$FFFB (R1)
VT_SPU_VEC_RESET  = $4FFC       ; shared RAM slot read by SPU $FFFC-$FFFD (R1)

; --- VT_SPU_CTRL ($4162) values (defined in regs/vt_sys.inc; R1) ---
VT_SPU_RUN        = $0D         ; release reset; R14 restarts at VT_SPU_VEC_RESET
VT_SPU_HOLD_RESET = $00         ; hold SPU in reset (written by stock firmware)

; --- Stock 2 KiB SPU ROM software mailbox ($4860-$48CF; live ROM dump) ---
; Software convention of the built-in ROM only, not hardware registers.
; Full SPU-side layout: disasm/spu_ram.inc. Usage: docs/spu-rom.md.
VT_SPU_ROM_IRQ_ADPCM = $40AE    ; VT_SPU_VEC_IRQ value: four ADPCM channels
VT_SPU_ROM_IRQ_SYNTH = $430D    ; VT_SPU_VEC_IRQ value: four synth voices
VT_SPU_ROM_RESET  = $45E2       ; VT_SPU_VEC_RESET value
VT_SPU_ROM_NOP    = $45E0       ; VT_SPU_VEC_NMI value (NOP, RTI)
VT_SPU_ROM_CH_PTR = $4860       ; 4 x 24-bit flash sample pointers (4-byte stride)
VT_SPU_ROM_BUSY   = $4867       ; 1 while the SPU IRQ handler runs
VT_SPU_ROM_TMR_LO = $486B       ; negative 16-bit timer reload low (-> SPU_TMR_LO)
VT_SPU_ROM_TMR_HI = $486F       ; negative 16-bit timer reload high (-> SPU_TMR_HI)
VT_SPU_ROM_PITCH  = $488A       ; 4 x pitch ($488A-$488D): rate = timer * (pitch + 1) / 256
VT_SPU_ROM_TRIG   = $48A4       ; channel 0-3 trigger bitmask
VT_SPU_ROM_ACT    = $48A5       ; channel 0-3 active bitmask
VT_SPU_ROM_STOP   = $48A6       ; channel 0-3 stop bitmask
VT_SPU_ROM_CMD    = $48AB       ; acts on change: $80 = $2810 + timer restart, else $2811-$2832
VT_SPU_ROM_MODE   = $48AC       ; output mode ($00 mono; nonzero stereo)
VT_SPU_ROM_DSP    = $48AD       ; 35-byte payload for SPU $2810-$2832 ($48AD-$48CF)

VT_SPU_CH0_MASK   = %00000001   ; stock ROM mailbox channel 0 bit
VT_SPU_CH1_MASK   = %00000010   ; stock ROM mailbox channel 1 bit
VT_SPU_CH2_MASK   = %00000100   ; stock ROM mailbox channel 2 bit
VT_SPU_CH3_MASK   = %00001000   ; stock ROM mailbox channel 3 bit
VT_SPU_OUT_MONO   = %00000000   ; stock ROM mono mix
VT_SPU_OUT_STEREO = %00000001   ; stock ROM stereo (split unconfirmed, docs/spu-rom.md)
