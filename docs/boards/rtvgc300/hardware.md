# VT389 board (`rtvgc300`)

Hardware seen in the `rtvgc300` dump ([R21]), whose PCB is marked VT389.
Do not assume these [vt389.toml](../../../hwref/regs/vt389.toml) registers exist on an A6Plus.

The routines behind these facts are labelled in [disasm/rtvgc300](../../../disasm/rtvgc300).
All claims here carry `dump` evidence; none is tested on a console.

## Memory DMA

The `VT389_DMA_*` block copies CPU memory, for example into `VT_WIN_OAM`.
Write source to `VT389_DMA_SRC_LO` and `VT_SPR_DMA_HI`, destination to `VT389_DMA_DST_LO`/`HI`, then length and `VT389_DMA_CTRL`.

## UART receive

Received bytes land in a 256-byte RAM ring without polling:

1. Set `VT_PERIPH_MUX` bit 1, then Port D bit 4 in `VT_PINMUX_D` and `VT_GPIO_D_DIR`.
2. Set `VT_UART_STAT` bit 7, then write the control byte and [baud divider](../../uart.md#baud-rate-and-clock).
3. Write `$6A` (undecoded RX control) to `VT389_UART_RX_CTRL`, `$00` to `VT389_UART_RX_HEAD` and the RAM page to `VT389_UART_RX_PAGE`.
4. Pulse `VT389_UART_RX_RESET`, then compare `VT389_UART_RX_HEAD` with your own read index.

## Keys, power and video

- `VT389_KEY_STAT` reads the power key and a likely volume key, active low.
- Clearing `VT_CPU_POWOFF` in `VT_CPU_CTRL` switches the board off.
- High-resolution mode uses 64 sprites of 8 bytes, with Y first and X last.
- The SPU starts in three undecoded steps (`$01`, `$05`, `$0D`) written to `VT_SPU_CTRL`.

## Caveats

- On VT389, `VT_SPR_DMA_HI` holds the DMA source high byte.
  It is not the 512-byte OAM trigger of MAME ([R1]) and NintendulatorNRS ([R14]).

[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R14]: ../../../hwref/sources.toml "NintendulatorNRS"
[R21]: ../../../hwref/sources.toml "rtvgc300 reference flash dump"
