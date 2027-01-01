# On-die boot ROM

What the VT369 executes at power-on before running code from external flash.
It occupies `VT_BOOT_ROM` (the upper half of `VT_ONDIE_ROM`); the lower half holds the [SPU ROM](spu-rom.md).

Register and bit names live in [vt_sys.toml](../hwref/regs/vt_sys.toml), [vt_spi.toml](../hwref/regs/vt_spi.toml) and [vt_i2c.toml](../hwref/regs/vt_i2c.toml).

```mermaid
flowchart LR
  RST["Power-on reset"] --> BYP{"VT_BOOT_BYPASS?"}
  BYP -->|"Yes"| XIP1["Enable XIP -> JMP ($FFFC)"]
  BYP -->|"No"| OTP["OTP/eFuse trim"]
  OTP --> QSPI["Quad SPI NOR init"]
  QSPI --> I2C{"24C16 on I2C?"}
  I2C -->|"Yes"| REC["Load 2 KiB to $0800 -> JMP $0808"]
  I2C -->|"No"| XIP2["Restore NES clock -> JMP ($FFFC)"]
```

**Table 1.** Boot ROM stages in the `vt369_otp` revision ([R17])

| Range | Stage | Key registers |
| --- | --- | --- |
| `$1800–$1824` | Boot bypass check | Clears `VT_BOOT_41CE`; if `VT_BOOT_BYPASS` is set, enables XIP and runs `JMP ($FFFC)` |
| `$1825–$19EF` | OTP/eFuse trim | Clocks 10 bits through `VT_OTP_*` into `VT_TRIM_HI` and `VT_TRIM_LO` |
| `$19F0–$1E43` | Quad SPI NOR init | Sets `VT_CPU_5MHZ`; `$66`/`$99` reset, `WRSR` QE, `VT_XIP_QUAD`, `VT_XIP_BUS_EN` |
| `$1E44–$1EF8` | External 24C16 hook | `VT_PB_I2C_HW` in `VT_PINMUX_B`, then `vt_i2c` at `$A0/$A1` |
| `$1EFB–$1F0C` | SPI NOR handoff | `VT_CPU_NES`; clears `VT_XIP_BUS_CPU2X`, sets `VT_XIP_BUS_EN`/`BIT1`, `JMP ($FFFC)` |

`WRSR` paths cover Winbond (`$31 $02`), Macronix (`$01 $40`) and two-byte (`$01 $40 $02`) flash chips.

A 24C16 answering on I²C takes over boot; see [recovery](recovery.md).
Otherwise the CPU jumps through `$FFFC` with `VT_BASE = 0`.
That vector sits in the last 8 KiB bank of the first 512 KiB of flash.

## Caveats

- The boot half varies across three VT369 revisions ([R17], [R33], [R34]); the SPU half never does.
- [disasm/vt369](../disasm/README.md#shared-vt369-on-die-rom-disasmvt369) maps the shared on-die ROM routines.

[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R33]: ../hwref/sources.toml "36pcase on-die ROM dump"
[R34]: ../hwref/sources.toml "lpgm240 on-die ROM dump"
