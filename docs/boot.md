# Boot loader and flash staging

Cold boot flow, menu handoff, flash staging cache and raw updater rules.
See [init](init.md) for per-peripheral hardware bring-up and game handoff.

Most details come from static disassembly of the reference [firmware](firmware.md).
Live probing confirmed `/GAMES` staging, `GAMETABL` caching and NOR XIP reads.

## Boot order

At power-on, the VT369 [on-die mask ROM](mask-rom.md) (`$1800–$1FFF`) runs first.
It trims eFuses, enables Quad SPI XIP and checks for a 24C16 rescue EEPROM.
Then it executes `JMP ($FFFC)` into external SPI NOR flash.

Default `VT_BASE=$0000` and 512 KiB mode (`$410B=$00`) map bank `$3F`
(`0x07E000`) to `$E000–$FFFF`.
Register pair `$4161:$4160` (`VT_BASE`) shifts flash in 8 KiB bank units.

1. `bank_3f:cold_crt0_entry` writes `"SYS/POTS.DLL"` and `$66C8` to `$0FE0–$0FF1`.
2. It relocates code into `$0800`, `$6000` and `$723A`, then copies `$FFF4–$FFF7`
   (`00 00 10 10`) into `$08D4–$08D7`.
3. `bank_3e:ldr_main` starts the [UART](debug.md#uart-debug-log) and probes
   the SD/MMC controller (`$4310–$4328`). No card-detect GPIO exists.

**Table 1.** Boot outcomes in `bank_3e:ldr_main` (observed in dump)

| Condition | Handoff | Target |
| --- | --- | --- |
| No card or SD error | `HANDOFF_MODE=$51/$52`, `VT_BASE=$0040` | `bank_7f` built-in menu |
| `/SYS/POTS.DLL` non-empty | `HANDOFF_MODE=$A5`, `VT_BASE=$0040` | `bank_7f` SD menu |
| Card valid, no `POTS.DLL` | Stays in `bank_3e` | Standalone `/GAMES` browser |

In `bank_7f`, holding A+B maps banks `$30–$33` under `VT_BASE=$0040`.
That launches the `STK 6005/6022 TEST` self-test ROM at `0x0E0000–0x0E7FFF`.
It tests standard NES PPU, APU and `$4016`/`$4017` buttons.

## Staging and `"GAMETABL"` cache

Selecting a stock SD game decodes its XOR-masked path (`0x0E8000`) to `$0FE0`.
`bank_7f:menu_launch_sd` writes `HANDOFF_MODE=$FFFF`, resets `VT_BASE=$0000`
and jumps via `$FFF8` to `bank_3f:menu_handoff_entry`.

Before erasing flash, `ram_0800:gametabl_check` scans up to 16 blocks
(`0x100000–0x1FFFFF`) at offset `+0xFF00` for `"GAMETABL"`.
On a matching directory and filename, it skips flashing and launches `0x100000`.

On a cache miss, RAM code (`$0800`, `$6000`) suspends XIP and reprograms flash:

- Erases `((size + 512) >> 16) + 1` blocks (`0xD8`) from `0x100000`.
- Strips the 16-byte header and writes 256-byte pages (`0x32`) via `$4355` DMA.
- Writes the 48-byte `"GAMETABL"` tag to `+0xFF00` of the final block.
- Restores XIP (`$4300` `$26 -> $2A`), sets `VT_BASE=$0080` and runs `JMP ($FFFC)`.

The dump still holds a cached ROM at `0x100000` (`0x10FF00` tag).
An older trailing tag also remains at `0x14FF00` (observed).
The owner's console matches `bank_3f` (`0x07FFF8`) but differs at `bank_7f`
(`$EBC4` vs `$E611`) and `0x200000`.

## Firmware updater hazards

Selecting `/GAMES/SDSYSTEM.BIN` runs `spi_erase_sys` and `flash_stream_raw`.
It erases blocks from `0x000000` before writing, wiping `bank_3f` (`0x070000`).
There is no checksum, read-verify or fallback slot.

`spi_erase_sys` also uses an 8-bit counter (`blocks = size >> 16`).
Any file under 64 KiB wraps `0 -> 255` and erases 256 blocks (the whole chip).
Prefer `/GAMES` `.NES` or `.BIN` loads; they touch only `0x100000–0x1FFFFF`.
