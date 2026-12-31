; SPU-side probe binary linked at SPU $1800 (main CPU $4800).
; Assembled with `ca65 --cpu 6502` using SPU-only hardware definitions.
; Fixed entry jump table at $1800: RESET=$1800, IRQ=$1803, NMI=$1806.

.include "spu_hw.inc"

; Shared RAM mailbox ($1900-$1915 <-> main CPU $4900-$4915)
MB_MAGIC    = $1900             ; 4B: "SPU!"
MB_PRAM     = $1904             ; 4B: [$0200, $0A00, $1200, $17FF] after writes
MB_SROM     = $1908             ; 4B: on-die SPU ROM $4000-$4003
MB_OP_PHX   = $190C             ; 1B: spu_phx/spu_plx round-trip (expect $A5)
MB_OP_DBK   = $190D             ; 1B: spu_setdbk/spu_getdbk round-trip (expect $07)
MB_EXTDATA  = $190E             ; 2B: SPI NOR extdata $00:$0000 (expect "BN", PRG0_SIG)
MB_IRQ_CNT  = $1910             ; 2B: sample-timer IRQ counter
MB_HB_CNT   = $1912             ; 2B: main-loop heartbeat counter
MB_CMD      = $1914             ; 1B: main->SPU command (bit 0 = enable DAC tone)
MB_PHASE    = $1915             ; 1B: square-wave phase counter

.segment "CODE"

; Fixed 3-entry vector table at $1800 (copied verbatim to $4800 by main CPU)
entry_reset:
    jmp spu_reset               ; $1800
entry_irq:
    jmp spu_irq                 ; $1803
entry_nmi:
    rti                         ; $1806

spu_reset:
    sei
    cld
    ldx #$FF
    txs

    ; 1. Write alive magic "SPU!" to shared RAM.
    lda #'S'
    sta MB_MAGIC+0
    lda #'P'
    sta MB_MAGIC+1
    lda #'U'
    sta MB_MAGIC+2
    lda #'!'
    sta MB_MAGIC+3

    ; 2. Probe SPU private RAM size (2 KiB $0000-$07FF vs 6 KiB $0000-$17FF).
    ; $0200, $0A00, and $1200 alias modulo $0800 if private RAM is 2 KiB:
    ;   6 KiB RAM     -> 11 22 33 44
    ;   2 KiB mirror  -> 33 33 33 44
    ;   2 KiB unmap   -> 11 xx xx xx
    lda #$11
    sta $0200
    lda #$22
    sta $0A00
    lda #$33
    sta $1200
    lda #$44
    sta $17FF
    lda $0200
    sta MB_PRAM+0
    lda $0A00
    sta MB_PRAM+1
    lda $1200
    sta MB_PRAM+2
    lda $17FF
    sta MB_PRAM+3

    ; 3. Read first 4 bytes of on-die 2 KiB SPU ROM ($4000-$4003).
    ldx #0
@rd_rom:
    lda SPU_ROM_BASE,x
    sta MB_SROM,x
    inx
    cpx #4
    bne @rd_rom

    ; 4. Test VT3xx custom opcodes and 24-bit SPI NOR extdata read.
    ldx #$A5
    spu_phx
    ldx #$00
    spu_plx
    stx MB_OP_PHX

    lda #$07
    spu_setdbk
    lda #$00
    spu_getdbk
    sta MB_OP_DBK

    ; extdata addresses are relative to VT_BASE (R1, R14), so $00:$0000 is the
    ; start of this ROM's PRG: the "BNK0" signature.
    lda #$00
    spu_setdbk
    ldx #0
    spu_ldabank_abx $0000
    sta MB_EXTDATA+0
    inx
    spu_ldabank_abx $0000
    sta MB_EXTDATA+1

    ; 5. Silence DACs and start sample timer IRQ ($2100-$2102).
    lda #0
    sta SPU_DAC0_HI
    sta SPU_DAC0_LO
    sta SPU_DAC1_HI
    sta SPU_DAC1_LO
    sta MB_IRQ_CNT+0
    sta MB_IRQ_CNT+1
    sta MB_HB_CNT+0
    sta MB_HB_CNT+1
    sta MB_PHASE

    lda #$00
    sta SPU_TMR_LO
    lda #$F0                    ; reload -4096: 5.2 kHz IRQ (R1 clock) or 2.6 kHz (R14)
    sta SPU_TMR_HI
    lda #(SPU_TMR_EN | SPU_TMR_IRQ_EN)
    sta SPU_TMR_CTRL
    cli

@idle:
    inc MB_HB_CNT+0
    bne @idle
    inc MB_HB_CNT+1
    jmp @idle

spu_irq:
    pha
    spu_phx
    lda #0
    sta SPU_TMR_ACK             ; acknowledge timer IRQ before RTI
    inc MB_IRQ_CNT+0
    bne @chk_tone
    inc MB_IRQ_CNT+1
@chk_tone:
    lda MB_CMD
    and #$01
    beq @silent
    inc MB_PHASE
    lda MB_PHASE
    and #$04                    ; IRQ rate / 8: ~655 Hz (R1 clock) or ~328 Hz (R14)
    beq @neg
    ldx #$20                    ; +0x2000 signed 16-bit
    jmp @wr_dac
@neg:
    ldx #$E0                    ; -0x2000 signed 16-bit
    jmp @wr_dac
@silent:
    ldx #$00
@wr_dac:
    lda #$00
    stx SPU_DAC0_HI
    sta SPU_DAC0_LO             ; low byte write latches the sample
    stx SPU_DAC1_HI
    sta SPU_DAC1_LO
    spu_plx
    pla
    rti
