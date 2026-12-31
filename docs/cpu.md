# Main CPU extensions

VT369 main-CPU features beyond a standard 2A03: 3× clock speed, hardware multiply/divide and region flags.
Register definitions live in [vt_sys.toml](../regs/vt_sys.toml) and [vt_alu.toml](../regs/vt_alu.toml) ([vt_sys.inc](../src/inc/vt_sys.inc), [vt_alu.inc](../src/inc/vt_alu.inc)).

## 3× CPU clock (`CPU5M`)

The stock launcher enters games at standard NES speed (`VT_CPU_NES`, `$21`).
Writing `VT_CPU_FULL` (`$A1`) to `VT_CPU_CTRL` enables `CPU5M` (`5.37 MHz`) and extended DMA access.
Live [tester](../src/README.md) runs measured roughly 3× loop throughput per frame on silicon.

- Switch to `VT_CPU_FULL` before [SDHC DMA](boards/a6plus/sd-card.md#sdhc-sector-dma-from-homebrew), and restore `VT_CPU_NES` for NES-timed code.
- `VT_XIP_BUS_CPU2X` (`$411F` bit 0) models a separate 2× CPU clock in R14.
  Stock firmware clears it; console behavior is [open](todo.md).

## Hardware multiplier and divider

A memory-mapped math unit (`$4130–$4137`) performs unsigned 16×16→32-bit multiply and 32÷16→32-bit divide with 16-bit remainder.
Roles come from MAME (R1) and NintendulatorNRS (R14); live console verification via [tester](../src/README.md) is open.

All multi-byte operands and results are little-endian in `VT_ALU_OP0–3` and `VT_ALU_MUL_LO/HI`:

1. **Multiply (`16×16`):** Load multiplicand into `VT_ALU_OP0–1` (zero `OP2–3`) and multiplier into `VT_ALU_MUL_LO/HI`.
   Writing `VT_ALU_MUL_HI` starts the multiply; read the 32-bit product from `VT_ALU_OP0–3`.
2. **Divide (`32÷16`):** Load dividend into `VT_ALU_OP0–3` and divisor into `VT_ALU_DIV_LO/HI`.
   Writing `VT_ALU_DIV_HI` starts the divide (zero divisor is a no-op).
   Read the quotient from `VT_ALU_OP0–3` and remainder from `VT_ALU_MUL_LO/HI`.

Poll `VT_ALU_DIV_LO` until zero before reading results.
R14 models a 16- or 32-cycle busy countdown; R1 always reads zero.
`VT_ALU_RESULT` (`$4138–$413D`) mirrors the six output bytes in R1 and R14.

## Region status

`VT_REGION_STAT` (`$4119`) exposes NTSC/PAL (`VT_REGION_PAL`) and 60/50 Hz (`VT_REGION_50HZ`) flags (R1, R3, R13).
Built-in flash games mask it with `AND #$18`; R14 returns zero.
Live silicon readback is [open](todo.md).
