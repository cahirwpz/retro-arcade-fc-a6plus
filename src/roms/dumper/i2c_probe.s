; Read-only bit-banged I2C probe for device $E0/$E1 on VT36x Port B bits 6-7
; (VT_GPIO_B_DIR $4148, VT_GPIO_B_OUT $414B; bit 7 = SCL, bit 6 = SDA).
; Matches bank_7f ($E52C-$E6EF) timing and reads regs $08, $09, $C1 (64 B),
; and single-byte probes of regs $00-$0F.

.include "dumper.inc"

.segment "CODE"

; ----------------------------------------------------------------------------
; Probe I2C device $E0/$E1 (read-only) and save regs $08, $09, $C1, $00-$0F
; ----------------------------------------------------------------------------
.proc probe_i2c_e0
    lda #0
    sta res_i2c_ack

    ; Save pin-mux state and switch Port B bits 6-7 to GPIO (preserving SD/LCD).
    lda VT_PINMUX_4156
    pha
    and #<(~VT_PB_I2C_SW)
    sta VT_PINMUX_4156
    lda VT_GPIO_415E
    pha
    and #<(~(VT_415E_BIT6 | VT_415E_I2C_HW))
    sta VT_GPIO_415E

    ; Initialize Port B direction shadow preserving bits 0-5 (LCD D/C = bit 1).
    lda VT_GPIO_B_DIR
    ora #VT_PB_I2C_SW           ; SCL + SDA outputs
    sta i2c_dir
    sta VT_GPIO_B_DIR
    ldx #$0A
    jsr i2c_delay
    lda VT_GPIO_B_OUT
    ora #VT_PB_I2C_SW           ; SCL=1, SDA=1 (idle bus)
    sta VT_GPIO_B_OUT
    ldx #$14
    jsr i2c_delay

    ; 1) Probe reg $08 (8 bytes) and record ACK bits 0..2.
    lda #$08
    sta tmp2                    ; reg
    lda #8
    sta i2c_cnt
    SET_PTR res_i2c_08
    jsr i2c_read_reg
    lda tmp3                    ; tmp3 holds 3-bit ACK mask from this xfer
    sta res_i2c_ack

    ; 2) Read reg $09 (8 bytes).
    ldx #$14
    jsr i2c_delay
    lda #$09
    sta tmp2
    lda #8
    sta i2c_cnt
    SET_PTR res_i2c_09
    jsr i2c_read_reg

    ; 3) Read reg $C1 (64 bytes; bank_7f loads 60 bytes into $0106-$0141).
    ldx #$14
    jsr i2c_delay
    lda #$C1
    sta tmp2
    lda #64
    sta i2c_cnt
    SET_PTR res_i2c_c1
    jsr i2c_read_reg
    lda tmp3
    and #$01
    beq @scan_low
    lda res_i2c_ack
    ora #$08                    ; bit 3 = $E0 ACK on reg $C1
    sta res_i2c_ack

@scan_low:
    ; 4) If $E0 ACKed at least once, single-byte read regs $00..$0F.
    lda res_i2c_ack
    beq @restore_mux
    lda #0
    sta tmp1                    ; reg index 0..15
@low_loop:
    lda tmp1
    sta tmp2
    lda #1
    sta i2c_cnt
    lda #<res_i2c_low
    clc
    adc tmp1
    sta ptr_lo
    lda #>res_i2c_low
    adc #0
    sta ptr_hi
    jsr i2c_read_reg
    inc tmp1
    lda tmp1
    cmp #16
    bne @low_loop

@restore_mux:
    ; Restore saved pin-mux registers.
    pla
    sta VT_GPIO_415E
    pla
    sta VT_PINMUX_4156
    rts
.endproc

; Read i2c_cnt bytes (1..64) from I2C $E0/$E1 register tmp2 into (ptr_lo).
; Sets tmp3 bits: bit 0 = $E0 ACK, bit 1 = reg ACK, bit 2 = $E1 ACK.
.proc i2c_read_reg
    lda #0
    sta tmp3

    jsr i2c_start
    lda #$E0
    jsr i2c_write_byte
    bcs @no_ack0
    lda tmp3
    ora #$01
    sta tmp3
@no_ack0:
    ldx #$01
    jsr i2c_delay

    lda tmp2
    jsr i2c_write_byte
    bcs @no_ack1
    lda tmp3
    ora #$02
    sta tmp3
@no_ack1:
    ldx #$01
    jsr i2c_delay

    jsr i2c_start               ; repeated START
    lda #$E1
    jsr i2c_write_byte
    bcs @no_ack2
    lda tmp3
    ora #$04
    sta tmp3
@no_ack2:
    ldx #$02
    jsr i2c_delay

    ldy #0
@rd_loop:
    sty tmp0
    iny
    cpy i2c_cnt
    bcc @do_ack                 ; more bytes remain -> send ACK (A=1)
    lda #0                      ; last byte -> send NACK (A=0)
    beq @read_one
@do_ack:
    lda #1
@read_one:
    jsr i2c_read_byte
    ldx #$01
    jsr i2c_delay
    ldy tmp0
    lda i2c_byte
    sta (ptr_lo),y
    iny
    cpy i2c_cnt
    bcc @rd_loop

    jmp i2c_stop
.endproc

; ----------------------------------------------------------------------------
; Low-level bit-banged I2C primitives (matching bank_7f:$E52C-$E63A)
; ----------------------------------------------------------------------------
.proc i2c_delay
    lda #$3C
    sta i2c_dly
@inner:
    dec i2c_dly
    bne @inner
    dex
    bne i2c_delay
    rts
.endproc

.proc i2c_scl_hi
    lda VT_GPIO_B_OUT
    ora #VT_PB_I2C_SCL
    sta VT_GPIO_B_OUT
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_scl_lo
    lda VT_GPIO_B_OUT
    and #<(~VT_PB_I2C_SCL)
    sta VT_GPIO_B_OUT
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_sda_hi
    lda VT_GPIO_B_OUT
    ora #VT_PB_I2C_SDA
    sta VT_GPIO_B_OUT
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_sda_lo
    lda VT_GPIO_B_OUT
    and #<(~VT_PB_I2C_SDA)
    sta VT_GPIO_B_OUT
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_sda_in
    lda i2c_dir
    and #<(~VT_PB_I2C_SW)
    ora #VT_PB_I2C_SCL          ; SCL output, SDA input
    sta i2c_dir
    sta VT_GPIO_B_DIR
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_sda_out
    lda i2c_dir
    ora #VT_PB_I2C_SW           ; SCL + SDA outputs
    sta i2c_dir
    sta VT_GPIO_B_DIR
    ldx #$01
    jmp i2c_delay
.endproc

.proc i2c_start
    jsr i2c_sda_hi
    jsr i2c_scl_hi
    jsr i2c_sda_lo
    jmp i2c_scl_lo
.endproc

.proc i2c_stop
    jsr i2c_sda_lo
    jsr i2c_scl_hi
    jsr i2c_sda_hi
    jmp i2c_scl_lo
.endproc

; Write byte in A (MSB first), poll ACK on SDA. Returns C=0 on ACK, C=1 on NACK.
.proc i2c_write_byte
    sta i2c_byte
    jsr i2c_scl_lo
    ldy #8
@bit:
    lda i2c_byte
    and #$80
    bne @hi
    jsr i2c_sda_lo
    jmp @clk
@hi:
    jsr i2c_sda_hi
@clk:
    jsr i2c_scl_hi
    jsr i2c_scl_lo
    asl i2c_byte
    dey
    bne @bit

    ; Poll SDA low for slave ACK (~4 ms timeout; instant on live ACK).
    jsr i2c_sda_in
    jsr i2c_scl_hi
    ldx #$20
@ack_outer:
    ldy #$10
@ack_inner:
    lda VT_GPIO_B_OUT
    and #VT_PB_I2C_SDA
    beq @got_ack
    dey
    bne @ack_inner
    dex
    bne @ack_outer
    ; Timed out -> NACK
    jsr i2c_sda_out
    jsr i2c_scl_lo
    sec
    rts
@got_ack:
    jsr i2c_sda_out
    jsr i2c_scl_lo
    clc
    rts
.endproc

; Read 8 bits into i2c_byte (MSB first); send ACK if A != 0, NACK if A == 0.
.proc i2c_read_byte
    pha
    lda #0
    sta i2c_byte
    jsr i2c_sda_in
    ldy #8
@bit:
    jsr i2c_scl_hi
    asl i2c_byte
    lda VT_GPIO_B_OUT
    and #VT_PB_I2C_SDA
    beq @zero
    inc i2c_byte
@zero:
    jsr i2c_scl_lo
    dey
    bne @bit

    jsr i2c_sda_out
    pla
    bne @send_ack
    jsr i2c_sda_hi              ; NACK
    jmp @clk_ack
@send_ack:
    jsr i2c_sda_lo              ; ACK
@clk_ack:
    jsr i2c_scl_hi
    jmp i2c_scl_lo
.endproc
