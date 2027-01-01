# Main CPU extensions

VT369 main-CPU features beyond a standard 2A03: 3× clock speed, hardware multiply/divide and region flags.
Register definitions live in [vt_sys.toml](../hwref/regs/vt_sys.toml) and [vt_alu.toml](../hwref/regs/vt_alu.toml).

## 3× CPU clock (`CPU5M`)

`VT_CPU_NES` runs the CPU at standard NES speed.
Writing `VT_CPU_FULL` to `VT_CPU_CTRL` enables `CPU5M` (`5.37 MHz`) and extended DMA access.
Live A6Plus runs ([R29], [R35]) measured 3.00× loop throughput per frame on silicon.

- Switch to `VT_CPU_FULL` before [SD DMA](sd-dma.md), and restore `VT_CPU_NES` for NES-timed code.
- `VT_XIP_BUS_CPU2X` models a separate 2× CPU clock in NintendulatorNRS ([R14]); silicon behavior is [open](todo.md).

## Hardware multiplier and divider

A memory-mapped math unit performs unsigned 16×16→32-bit multiply and 32÷16→32-bit divide with 16-bit remainder.
All multi-byte operands and results are little-endian in `VT_ALU_OP0–3` and `VT_ALU_MUL_LO/HI`:

1. **Multiply (`16×16`):** Load multiplicand into `VT_ALU_OP0–1` (zero `OP2–3`) and multiplier into `VT_ALU_MUL_LO/HI`.
   Writing `VT_ALU_MUL_HI` starts the multiply; poll `VT_ALU_DIV_LO` until zero, then read `VT_ALU_OP0–3`.
2. **Divide (`32÷16`):** Load dividend into `VT_ALU_OP0–3` and divisor into `VT_ALU_DIV_LO/HI`.
   Writing `VT_ALU_DIV_HI` starts the divide (zero divisor is a no-op).
   Poll `VT_ALU_DIV_LO` until zero, then read quotient (`VT_ALU_OP0–3`) and remainder (`VT_ALU_MUL_LO/HI`).

```asm
; Unsigned 16x16 multiply: A_lo/hi * B_lo/hi -> VT_ALU_OP0..3
    lda a_lo
    sta VT_ALU_OP0
    lda a_hi
    sta VT_ALU_OP1
    lda #$00
    sta VT_ALU_OP2
    sta VT_ALU_OP3
    lda b_lo
    sta VT_ALU_MUL_LO
    lda b_hi
    sta VT_ALU_MUL_HI        ; starts multiply
@wait:
    lda VT_ALU_DIV_LO        ; busy flag (nonzero while running)
    bne @wait
```

## Region status

`VT_REGION_STAT` exposes NTSC/PAL (`VT_REGION_PAL`) and 60/50 Hz (`VT_REGION_50HZ`) flags.
Firmware dumps test both flags to select a [palette DMA path](vram.md#ntsc-palette-dma).

## Caveats

- Two multiplies and one divide gave correct results on the A6Plus (`observed`, [R35]).
- [R14] models a 16- or 32-cycle ALU busy countdown; [R1] always reads zero.
  Keep polling: the A6Plus run did not show which is right ([todo](todo.md)).
  `VT_ALU_RESULT` mirrors the six output bytes in [R1] and [R14].
- `VT_REGION_STAT` roles come from [R1], NESdev ([R3]) and VT18 docs ([R13]).
  The A6Plus reads `$00` ([R35]), which means NTSC at 60 Hz.
  [R14] always returns zero, so this does not prove that the flags work.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R29]: ../hwref/sources.toml "A6Plus console run: 3x CPU speed"
[R35]: ../hwref/sources.toml "A6Plus console run: tests 1-6"
