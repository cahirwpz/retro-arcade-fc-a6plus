# Boot process and flash staging

End-to-end A6Plus boot from VT369 on-die silicon ROM through SPI NOR staging.
Homebrew authors mainly need [staging cache](#staging-and-gametabl-cache) and [updater hazards](#firmware-updater-hazards).
See [init](init.md) for launch handoff and [spu](../../spu.md) / [spu-rom](../../spu-rom.md) for the sound CPU.

## Stage 0: on-die boot ROM

The VT369 first runs its [on-die boot ROM](../../boot-rom.md), which starts the SPI flash.
A dump of the owner's console confirmed it (Fletcher-16 `0x0B86`, [R17](../../../hwref/sources.toml)).

No 24C16 sits on the PCB.
One on the TF slot can take over the boot ([recovery](../../recovery.md)).

## Stage 1: SPI NOR loader

By default, `VT_BASE=$0000` and `VT_PRG_512K` map `bank_3f`
(`0x07E000`) to `$E000–$FFFF`.
`bank_3f:cold_crt0_entry` seeds `"SYS/POTS.DLL"` at `$0FE0`, copies code to
`$0800`/`$6000`/`$723A`, then enters `bank_3e:ldr_main`.

`bank_3e:ldr_main` starts [UART](../../uart.md) and probes SD/MMC.
No card-detect GPIO exists.

**Table 1.** Boot outcomes in `bank_3e:ldr_main` (observed in dump)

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
- Strips the 16-byte header and writes 256-byte pages (`0x32`) via `VT_SPI_DMA_TRIG`.
- Writes the 48-byte `"GAMETABL"` tag to `+0xFF00` of the final block.
- Restores XIP (`VT_XIP_STD`, then `VT_XIP_QUAD`), sets `VT_BASE=$0080` and runs `JMP ($FFFC)`.

## Firmware updater hazards

`/GAMES/SDSYSTEM.BIN` runs `spi_erase_sys` and `flash_stream_raw` from
`0x000000`, wiping `bank_3f` with no checksum or fallback.
Its 8-bit block counter wraps `0 -> 255` for files under 64 KiB, erasing
the whole chip.
Prefer `/GAMES` `.NES`/`.BIN` loads; they touch only `0x100000–0x1FFFFF`.
