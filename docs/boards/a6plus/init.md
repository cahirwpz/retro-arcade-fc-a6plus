# Stock firmware handoff and init

Hardware state a launched ROM inherits at `RESET`, and which firmware stage sets it up.
Launch handoff is observed on hardware; per-stage init roles come from reference [firmware](firmware.md) disassembly.

## Game launch handoff

Before launch, the RAM stub disables VT36x video and DMA extensions (`$2010`, `$2051`, `$4034`, `$412D`).
It configures the game's mapper window and CHR bases ([banking](../../banking.md), [video](../../video.md#leaving-an-extended-mode)), clears RAM and runs `JMP ($FFFC)`.

- **Inherited live:** Active ST7789 display, LCDC scanout, backlight, AV routing, SPI XIP and live TX [UART](../../uart.md).
- **Owned by your ROM:** Full 6502 control, standard NES/MMC3 registers and any VT369 extensions you enable.
- **Not provided:** No resident OS, syscalls, menu-return hotkey, SD/AV hot-plug polling or automatic SD saves.

## Stock firmware bring-up

The stock firmware acts as a bare-metal BIOS and launcher via `VT_BASE` (`$4161:$4160`):

- **Stage 1 (`bank_3c`–`3f`, `VT_BASE=$0000`):** Compiled C (`cc65`) TF-card loader running on cold reset and SD launches.
- **Stage 2 (`bank_7e`–`7f`, `VT_BASE=$0040`):** Assembly menu handling navigation, I²C stubs, self-test and built-in games.

**Table 1.** Hardware bring-up by stock firmware stage (observed in reference dump)

| Subsystem | Stage | Key registers | Responsibility |
| --- | --- | --- | --- |
| CPU and RAM | 1 and 2 | `$0100–$0105`, `$3000–$3FFF` | Silence PPU/APU/IRQs, zero RAM/NTRAM, set NMI/IRQ stubs |
| SoC mode | 1 and 2 | `$4100–$410B`, `$411C`, `$4160–$4169` | Unlock VT36x mode, set 512 KiB window and clocks |
| LCD and LCDC | 1 and 2 | `$2040–$2049`, `$4144–$41EB`, `$41BA` | Init [ST7789](panel.md), mux pins to LCDC, enable backlight |
| Analog AV-out | 1 and 2 | `$4153` bit 0, `$4120` bit 4 | Sample AV-detect pin once at boot and route output |
| I²C chip | 2 only | `$4148`, `$414B` | Load 60-byte menu stubs from `$E0/$E1` reg `$C1` |
| SD/MMC host | 1 only | `$4213`, `$4310–$4347`, `$2030` | Init 4-bit SD bus and read-only [DMA](sd-card.md) |
| SPI NOR | 1 (RAM) | `$411F`, `$4214`, `$4300–$4363` | Suspend XIP, erase/program flash, re-enter [XIP](boot.md) |
| Debug UART | 1 only | `$4144/$4155`, `$4198–$419D` | Start debug [UART](../../uart.md) TX on Port A bit 7 |
| Pad and APU | 1 and 2 | `$4000–$4017` | Poll `$4016`/`$4017` pads; use primary [APU](hardware.md) only |

## Firmware interrupts

Both stages route NMI to `$0100`, route IRQ to `$0103` and disable APU IRQs.
Stock code uses only OneBus scanline IRQs (`$4101–$4104`), never MMC3 `$C000–$E001`.
Stage 1 (`bank_3f:$FEB8`) chains mid-frame splits to swap CHR; all VT36x peripherals are polled.
