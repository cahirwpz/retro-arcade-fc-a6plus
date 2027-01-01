# On-die boot ROM

What the VT369 runs at power-on, before any code from external flash.
It fills `VT_BOOT_ROM`, the upper half of the 4 KiB `VT_ONDIE_ROM`.
The lower half holds the [SPU ROM](spu-rom.md).

Register and bit names come from [vt_sys](../hwref/regs/vt_sys.toml), [vt_spi](../hwref/regs/vt_spi.toml) and [vt_i2c](../hwref/regs/vt_i2c.toml).

**Table 1.** Boot ROM stages ([R17](../hwref/sources.toml))

| Range | Stage | Key registers |
| --- | --- | --- |
| `$1800–$1824` | Boot bypass check | Clears `VT_BOOT_41CE`; if `VT_BOOT_BYPASS` is set, enables XIP and runs `JMP ($FFFC)` |
| `$1825–$19EF` | OTP/eFuse trim | Clocks 10 bits through `VT_OTP_*` into `VT_TRIM_HI` and `VT_TRIM_LO` |
| `$19F0–$1E43` | Quad SPI NOR init | Sets `VT_CPU_5MHZ`; `$66`/`$99` reset, `WRSR` QE, `VT_XIP_QUAD`, then `VT_XIP_BUS_EN` |
| `$1E44–$1EF8` | External 24C16 hook | `VT_PB_I2C_HW` in `VT_PINMUX_B`, then `vt_i2c` at address `$A0/$A1` |
| `$1EFB–$1F0C` | SPI NOR handoff | `VT_CPU_NES`; clears `VT_XIP_BUS_CPU2X`, sets `VT_XIP_BUS_EN` and `VT_XIP_BUS_BIT1`, `JMP ($FFFC)` |

`WRSR` paths cover Winbond (`$31 $02`), Macronix (`$01 $40`) and two-byte (`$01 $40 $02`) flash chips.

A 24C16 that answers on I²C takes over the boot; see [recovery](recovery.md).
Otherwise the CPU jumps through `$FFFC` with `VT_BASE` = 0.
That vector sits in the last 8 KiB bank of the first 512 KiB of flash.

The boot half varies across the three known revisions, while the SPU half never does.
[disasm](../disasm/README.md#shared-vt369-on-die-rom-disasmvt369) maps the shared part.
