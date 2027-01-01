# Boot process and flash staging

End-to-end A6Plus boot from VT369 on-die silicon ROM through SPI NOR staging.
Homebrew authors mainly need [staging cache](#staging-and-gametabl-cache) and [updater hazards](#firmware-updater-hazards).
See [init](init.md) for launch handoff and [spu](../../spu.md) / [spu-rom](../../spu-rom.md) for the sound CPU.

```mermaid
flowchart TD
  S0["Stage 0: On-die boot ROM (R17)\nQuad SPI NOR init + 24C16 check"] --> S1["Stage 1: SPI NOR loader (bank_3e/3f)\nUART TX init + SD/MMC probe"]
  S1 -->|"No card / SD error"| M1["Stage 2 (bank_7f): Built-in menu"]
  S1 -->|"/SYS/POTS.DLL present"| M2["Stage 2 (bank_7f): Stock SD menu"]
  S1 -->|"Valid card, no POTS.DLL"| BR["/GAMES browser (bank_3e)"]
  BR --> CACHE{"GAMETABL cache hit?"}
  CACHE -->|"Hit"| RUN["VT_BASE=$0080 -> JMP ($FFFC)"]
  CACHE -->|"Miss"| FL["RAM flasher: erase & write 0x100000"]
  FL --> RUN
```

## Stage 0: on-die boot ROM

The VT369 first runs its [on-die boot ROM](../../boot-rom.md), which initializes external SPI NOR flash.
A live console dump confirmed it (Fletcher-16 `0x0B86`, A6Plus on-die ROM [R17]).

No 24C16 sits on the PCB.
An external 24C16 on the TF slot can take over boot ([recovery](../../recovery.md)).

## Stage 1: SPI NOR loader

With `VT_BASE=$0000` and `VT_PRG_512K`, `bank_3f` (`0x07E000`) maps to `$E000–$FFFF` (A6Plus dump [R16]).
`bank_3f:cold_crt0_entry` copies RAM routines to `$0800`/`$6000`/`$723A`, then enters `bank_3e:ldr_main`.
`bank_3e:ldr_main` starts [UART](../../uart.md) TX and probes SD/MMC without a card-detect GPIO.

**Table 1.** Boot outcomes in `bank_3e:ldr_main` (`dump`, [R16])

| Condition | Handoff | Target |
| --- | --- | --- |
| No card or SD error | `HANDOFF_MODE=$51/$52`, `VT_BASE=$0040` | `bank_7f` built-in menu |
| `/SYS/POTS.DLL` non-empty | `HANDOFF_MODE=$A5`, `VT_BASE=$0040` | `bank_7f` SD menu |
| Card valid, no `POTS.DLL` | Stays in `bank_3e` | Standalone `/GAMES` browser |

Holding A+B in `bank_7f` launches the `STK 6005/6022 TEST` ROM at `0x0E0000`.

## Staging and `"GAMETABL"` cache

Before flashing, `ram_0800:gametabl_check` scans `0x100000–0x1FFFFF` at `+0xFF00` for a matching `"GAMETABL"` path and filename.
On cache hit, it jumps straight to `0x100000`.
On cache miss, RAM code suspends XIP and reprograms flash:

- Erases `((size + 512) >> 16) + 1` blocks (`0xD8`) from `0x100000`.
- Strips the 16-byte header and writes 256-byte pages (`0x32`) via `VT_SPI_DMA_TRIG`.
- Writes the 48-byte `"GAMETABL"` tag to `+0xFF00` of the final block.
- Restores XIP (`VT_XIP_STD`, then `VT_XIP_QUAD`), sets `VT_BASE=$0080` and runs `JMP ($FFFC)`.

## UART boot codes

The loader configures [UART](../../uart.md) TX before launch and prints progress codes (`dump`, [R16]):

- **Boot and FAT:** `\r\n`, one dot per SD `ACMD41` retry and FAT16/32 sector metrics.
- **SPI erase:** `'6'` (iNES), `'0'` (`SDSYSTEM.BIN`), `'1'` (raw) and `'2'` (done).
- **SPI write and launch:** `'8'` (iNES), `'3'` (raw), `'4'` (page pair done) and `'5'` (alternate launch).
- **Unused helper:** Dead code (`bank_3e:uart_hexdump`) dumps 256 bytes of `$7A00` in uppercase hex.

## Firmware updater hazards

`/GAMES/SDSYSTEM.BIN` erases and streams raw flash from `0x000000`, wiping `bank_3f` with no checksum or fallback.
Its 8-bit block counter wraps `0 -> 255` for files under 64 KiB, erasing the whole chip.
Prefer `/GAMES` `.NES`/`.BIN` loads; they modify only `0x100000–0x1FFFFF`.

[R16]: ../../../hwref/sources.toml "A6Plus reference flash dump"
[R17]: ../../../hwref/sources.toml "A6Plus on-die ROM dump"
