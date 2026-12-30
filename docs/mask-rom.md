# VT369 internal mask ROM

Layout and behavior of the 4 KiB on-die ROM dumped from the owner's VT369.
No raw ROM bytes are committed.

## Identity and split

Live dumping via `src/dumper/` read 4,096 bytes from CPU `$1000–$1FFF`.
It matched byte-for-byte on read-back (observed on hardware).

**Table 1.** Owner VT369 internal mask ROM identity (observed on hardware)

| Field | Value |
| --- | --- |
| Size | 4,096 bytes (`0x1000`) |
| Fletcher-16 | `0x0B86` |
| SHA-1 | `eb2a0d4c79dc4c31bffed9ecdf0954765c19e9b1` |
| SHA-256 | `9ca482c2a818deeeec1bb412991a6a52123a62519b4d2d88fa4d9dce331d9c6b` |

The ROM divides cleanly into two 2 KiB halves:

- **`0x000–0x7FF` (`$1000` main / `$4000` SPU):**
  4-channel ADPCM/synth and 16-bit DAC firmware (`$4000–$46C9`).
  Reset enters `$45E2`; IRQs enter `$40AE` (ADPCM) and `$430D` (synth).
  It uses custom SPU opcodes (`vtadcx`, `vtsetdbk`, `vtldabank`) over
  `$1800–$18FF` ([SPU disassembly](../disasm/README.md#vt3xx-spu-disassembly-mame)).
- **`0x800–0xFFF` (`$1800–$1FFF` main CPU):**
  Standard 6502 on-die cold-boot ROM (`NMI=$1F19`, `RESET=$1800`, `IRQ=$1F18`).

## On-die cold-boot sequence

At power-on, the main CPU enters `$1800` before external SPI NOR runs.

**Table 2.** On-die boot ROM stages at `$1800–$1FFF` (observed in dump)

| Range | Stage | Key registers |
| --- | --- | --- |
| `$1800–$1824` | Boot bypass check | `$41CE=$00`; if `$412F` bit 4 set, enable XIP and `JMP ($FFFC)` |
| `$1825–$19EF` | OTP/eFuse trim | Clocks 10 bits via `$4127–$412A`/`$4125` into `$4178` and `$4126` |
| `$19F0–$1E43` | Quad SPI NOR init | `$411C=$A0`; JEDEC `$66`/`$99` reset, `WRSR` QE, `$4300` `$26->$2A`, `$411F\|=$10` |
| `$1E44–$1EF8` | 24C16 I²C rescue | Port B bits 2–3 (`$4156\|=$0C`), I²C `$4180–$4185` addr `$A0/$A1` |
| `$1EFB–$1F0C` | SPI NOR handoff | `$411C=$21`, `$411F = ($411F & $FE) \| $12`, `JMP ($FFFC)` |

Two Quad Enable (`WRSR`) paths cover Winbond (`$31 $02`), Macronix
(`$01 $40`) and two-byte (`$01 $40 $02`) SPI flash chips.

## 24C16 recovery loader

At `$1E44`, the boot ROM muxes Port B bits 2–3 to hardware I²C (`$4180–$4185`).
Those pins share the TF card slot.
It probes address `$A0/$A1` (standard 24C16 EEPROM) up to 32 times.

When a 24C16 responds, it reads 2,048 bytes into `$0800–$0FFF` and runs `JMP $0808`.
This runs before SPI NOR, enabling solderless recovery for a bricked flash
(see [debug](debug.md#de-bricking-spi-nor)).
