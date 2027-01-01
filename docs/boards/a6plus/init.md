# Stock firmware handoff and init

Hardware state a launched ROM inherits at `RESET`, and which firmware stage configures it.
Launch handoff is `observed` on hardware; per-stage init roles come from A6Plus [firmware](firmware.md) disassembly (`dump`, [R16]).

## Game launch handoff

Before launch, the RAM stub disables VT36x video and DMA extensions (`VT_PPU_MODE1`, `VT_SPR_TILE_SRC`, `VT_DMA_CTRL`, `VT_DMA_EXT`).
It configures the game's mapper window and CHR bases ([banking](../../banking.md), [video-modes](../../video-modes.md#symbolic-register-recipes)), clears RAM and runs `JMP ($FFFC)`.

- **Inherited live:** Active ST7789 display, LCDC scanout, backlight, AV routing, SPI XIP and live TX [UART](../../uart.md).
- **Owned by your ROM:** Full 6502 control, standard NES/MMC3 registers and any VT369 extensions you enable.
- **Not provided:** No resident OS, syscalls, menu-return hotkey, SD/AV hot-plug polling or automatic SD saves.

## Stock firmware bring-up

Stock firmware acts as a bare-metal BIOS and launcher via `VT_BASE_LO`/`HI`:

- **Stage 1 (`bank_3c`–`3f`, `VT_BASE=$0000`):** Compiled C (`cc65`) TF-card loader running on cold reset and SD launches.
- **Stage 2 (`bank_7e`–`7f`, `VT_BASE=$0040`):** Assembly menu handling navigation, I²C stubs, self-test and built-in games.

Group names such as `vt_sd` refer to files in [regs](../../../hwref/regs).

**Table 1.** Hardware bring-up by stock firmware stage (`dump`, [R16])

| Subsystem | Stage | Key registers | Responsibility |
| --- | --- | --- | --- |
| CPU and RAM | 1 and 2 | `$0100–$0105`, `VT_WIN_NTRAM` | Silence PPU/APU/IRQs, zero RAM/NTRAM, set NMI/IRQ stubs |
| SoC mode | 1 and 2 | `vt_banking`, `VT_CPU_CTRL`, `VT_ROM_CRYPT` | Unlock VT36x mode, set 512 KiB window and clocks |
| LCD and LCDC | 1 and 2 | `vt_lcdc`, `vt_gpio`, `VT_BL_CTRL` | Init [ST7789](panel.md), mux pins to LCDC, enable backlight |
| Analog AV-out | 1 and 2 | `VT_PD_AV_DET`, `VT_AV_CTRL` bit 4 | Sample AV-detect pin once at boot and route output |
| I²C chip | 2 only | `VT_GPIO_B_DIR`, `VT_GPIO_B_PIN` | Load 60-byte menu stubs from `$E0/$E1` reg `$C1` |
| SD/MMC host | 1 only | `vt_sd`, `VT_PPU_SYNC` | Init 4-bit SD bus and read-only [DMA](../../sd-dma.md) |
| SPI NOR | 1 (RAM) | `vt_spi`, `VT_XIP_BUS_CTRL` | Suspend XIP, erase/program flash, re-enter [XIP](boot.md) |
| Debug UART | 1 only | `vt_uart`, `VT_GPIO_A_DIR`, `VT_PINMUX_A` | Start debug [UART](../../uart.md) TX on Port A bit 7 |
| Pad and APU | 1 and 2 | `apu` | Poll `JOY1`/`JOY2_FRAME` pads; use primary [APU](hardware.md) only |

## Firmware interrupts and unused blocks

Both stages route NMI to `$0100`, route IRQ to `$0103` and disable APU IRQs.
Stock code uses only [OneBus scanline IRQs](../../irq.md) (`VT_IRQ_*`), never `MMC3_IRQ_*`; all VT36x peripherals are polled.

Stock firmware never touches `VT_PPU_MODE2`, `VT_BANK_MODE`, `VT_MAPPER_CTRL`, `VT_EXT_ROM_BANK`, `VT_SPR_DMA_HI` or the math unit.
For its observed video modes and split palette setup, see [video-modes](../../video-modes.md).

[R16]: ../../../hwref/sources.toml "A6Plus reference flash dump"
