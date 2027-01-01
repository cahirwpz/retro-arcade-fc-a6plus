# VT389 board (`rtvgc300`) hardware

Board overview for `rtvgc300` (dump [R21]), whose PCB is marked `GB-NO13-Main-VT389-2`.
Shared VT369 behavior lives in [video](../../video.md), [banking](../../banking.md), [vram](../../vram.md) and [uart](../../uart.md); VT389-only registers live in [vt389.toml](../../../hwref/regs/vt389.toml).
All findings below come from flash disassembly (`dump` evidence); none is tested on a console.

**Table 1.** Identified `rtvgc300` hardware (`dump`, [R21])

| Item | Finding | Evidence |
| --- | --- | --- |
| SoC | VT389 (unswapped opcodes; bundled MAME on-die ROM unverified) | `dump` |
| Storage | Parallel flash; no TF/SD card slot observed | `dump` |
| Peripherals | Power and likely volume keys, UART RX ring, CPU memory DMA | `dump` |
| Disassembly | Labelled routines in [disasm/rtvgc300](../../../disasm/rtvgc300) | `dump` |

## VT389-specific hardware

Do not assume these VT389 blocks exist on a VT369 board such as [A6Plus](../a6plus/hardware.md).

- **Memory DMA:** `VT389_DMA_*` copies CPU memory, for example into `VT_WIN_OAM`.
  Write source (`VT389_DMA_SRC_LO`, `VT_SPR_DMA_HI`), target (`VT389_DMA_DST_LO`/`HI`), then length and `VT389_DMA_CTRL`.
- **Keys and power:** `VT389_KEY_STAT` reads active-low power and volume keys; clearing `VT_CPU_POWOFF` powers off.
- **High-res sprites and SPU:** High-resolution mode uses 64 8-byte sprites (Y first, X last).
  SPU startup writes three undecoded steps (`$01`, `$05`, `$0D`) to `VT_SPU_CTRL`.

## UART receive ring

Received bytes land in a 256-byte RAM ring without polling:

1. Set `VT_PERIPH_MUX` bit 1, then Port D bit 4 in `VT_PINMUX_D` and `VT_GPIO_D_DIR`.
2. Set `VT_UART_STAT` bit 7, then write the control byte and [baud divider](../../uart.md#baud-rate-and-clock).
3. Write `$6A` (undecoded RX control) to `VT389_UART_RX_CTRL`, `$00` to `VT389_UART_RX_HEAD` and the RAM page to `VT389_UART_RX_PAGE`.
4. Pulse `VT389_UART_RX_RESET`, then compare `VT389_UART_RX_HEAD` against your read index.

## Caveats

- On VT389, `VT_SPR_DMA_HI` holds the DMA source high byte.
  It is not the 512-byte OAM trigger of MAME ([R1]) and NintendulatorNRS ([R14]).

[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R14]: ../../../hwref/sources.toml "NintendulatorNRS"
[R21]: ../../../hwref/sources.toml "rtvgc300 reference flash dump"
