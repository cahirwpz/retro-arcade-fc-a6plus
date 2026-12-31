# Boot process and flash staging

End-to-end A6Plus boot from VT369 on-die silicon ROM through SPI NOR staging.
Homebrew authors mainly need [staging cache](#staging-and-gametabl-cache) and [updater hazards](#firmware-updater-hazards).
See [init](init.md) for launch handoff and [spu](../../spu.md) / [spu-rom](../../spu-rom.md) for the sound CPU.

## Stage 0: on-die boot ROM

At power-on, the main CPU runs `$1800–$1FFF` from the 4 KiB internal ROM.
Live dumping confirmed `0x800–0xFFF` (Fletcher-16 `0x0B86`).
The full 4 KiB dump has SHA-1 `eb2a0d4c79dc4c31bffed9ecdf0954765c19e9b1`.

**Table 1.** On-die boot ROM stages at `$1800–$1FFF` (observed in live dump)

| Range | Stage | Key registers |
| --- | --- | --- |
| `$1800–$1824` | Boot bypass check | `$41CE=$00`; if `$412F` bit 4 set, enable XIP and `JMP ($FFFC)` |
| `$1825–$19EF` | OTP/eFuse trim | Clocks 10 bits via `$4127–$412A`/`$4125` into `$4178` and `$4126` |
| `$19F0–$1E43` | Quad SPI NOR init | `$411C=$A0`; `$66`/`$99` reset, `WRSR` QE, `$4300` `$26->$2A`, `$411F\|=$10` |
| `$1E44–$1EF8` | External 24C16 hook | Port B bits 2–3 (`$4156\|=$0C`), I²C `$4180–$4185` addr `$A0/$A1` |
| `$1EFB–$1F0C` | SPI NOR handoff | `$411C=$21`, `$411F = ($411F & $FE) \| $12`, `JMP ($FFFC)` |

`WRSR` paths cover Winbond (`$31 $02`), Macronix (`$01 $40`) and two-byte
(`$01 $40 $02`) flash chips.
No 24C16 sits on the PCB.
An external 24C16 on the TF slot loads 2 KiB to `$0800` and runs `JMP $0808`
([recovery](../../recovery.md)).

## Stage 1: SPI NOR loader

Default `VT_BASE=$0000` (`$4161:$4160`) and `$410B=$00` map `bank_3f`
(`0x07E000`) to `$E000–$FFFF`.
`bank_3f:cold_crt0_entry` seeds `"SYS/POTS.DLL"` at `$0FE0`, copies code to
`$0800`/`$6000`/`$723A`, then enters `bank_3e:ldr_main`.

`bank_3e:ldr_main` starts [UART](../../uart.md) and probes SD/MMC
(`$4310–$4328`). No card-detect GPIO exists.

**Table 2.** Boot outcomes in `bank_3e:ldr_main` (observed in dump)

| Condition | Handoff | Target |
| --- | --- | --- |
| No card or SD error | `HANDOFF_MODE=$51/$52`, `VT_BASE=$0040` | `bank_7f` built-in menu |
| `/SYS/POTS.DLL` non-empty | `HANDOFF_MODE=$A5`, `VT_BASE=$0040` | `bank_7f` SD menu |
| Card valid, no `POTS.DLL` | Stays in `bank_3e` | Standalone `/GAMES` browser |

Holding A+B in `bank_7f` launches the `STK 6005/6022 TEST` ROM at `0x0E0000`.

## Staging and `"GAMETABL"` cache

Before flashing, `ram_0800:gametabl_check` scans `0x100000–0x1FFFFF` at
`+0xFF00` for a matching `"GAMETABL"` directory and filename.
On cache hit, it jumps straight to `0x100000`.

On cache miss, RAM code (`$0800`, `$6000`) suspends XIP and reprograms flash:

- Erases `((size + 512) >> 16) + 1` blocks (`0xD8`) from `0x100000`.
- Strips the 16-byte header and writes 256-byte pages (`0x32`) via `$4355`.
- Writes the 48-byte `"GAMETABL"` tag to `+0xFF00` of the final block.
- Restores XIP (`$4300` `$26->$2A`), sets `VT_BASE=$0080` and runs `JMP ($FFFC)`.

## Firmware updater hazards

`/GAMES/SDSYSTEM.BIN` runs `spi_erase_sys` and `flash_stream_raw` from
`0x000000`, wiping `bank_3f` with no checksum or fallback.
Its 8-bit block counter wraps `0 -> 255` for files under 64 KiB, erasing
the whole chip.
Prefer `/GAMES` `.NES`/`.BIN` loads; they touch only `0x100000–0x1FFFFF`.
