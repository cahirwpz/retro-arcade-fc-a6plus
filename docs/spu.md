# VT3xx SPU (sound CPU)

Architecture of the VT369 sound coprocessor (`vt3xx_spu`).
Its [2 KiB ROM](spu-rom.md) holds a stock ADPCM and synth driver.
System firmware holds the SPU in reset (`$4162=$00`).

## Memory regions and isolation

The [tester](../src/README.md) ran code on the console's SPU on 2026-12-31.
Its timer runs at 10.74 MHz, as in R14; R1 assumes 21.48 MHz.
A test loop took 7 cycles instead of the 8 of a 6502.

The core adds `phx`/`phy`/`plx`/`ply`, `vtadcx`, `vtsetdbk`, `vtgetdbk` and
`vtldabank` for 24-bit flash reads.
R1 swaps `plx` (`$34`) and `ply` (`$3C`); the live ROM interrupt handler matches R14.

Opcode `$80` is `BRA` (console); R1 and R14 treat it as a two-byte `NOP`.

Only shared RAM (`$1800–$1FFF` ↔ `$4800–$4FFF`) bridges the two cores.
R14 also maps GPIO port B (`$4148–$414B`) at SPU `$2114–$2117`.
Main-CPU `$4162` controls SPU reset (`$0D` run, `$00` reset in R1).

**Table 1.** VT3xx SPU memory regions (MAME 0.285; live dump and tester)

| SPU range | Main CPU | Role |
| --- | --- | --- |
| `$0000–$17FF` | — | Private SPU RAM (6 KiB on the console; R3 lists 2 KiB) |
| `$1800–$1FFF` | `$4800–$4FFF` | 2 KiB shared RAM and vector backing |
| `$4000–$47FF` | `$1000–$17FF` | On-die 2 KiB SPU ROM (`$4000–$46C9`; R3 lists 4 KiB) |
| `$FFFA–$FFFF` | `$4FF8–$4FFD` | SPU vectors: NMI `$1FFA`, RESET `$1FFC`, IRQ `$1FF8` (R1) |
| `extdata` 24-bit | SPI NOR | Read-only sample bus, relative to `VT_BASE` (R1, R14) |

## SPU peripherals and interrupts

All SPU MMIO peripherals (`$2100–$2832`) are invisible to the main CPU.
See [spu_hw.inc](../src/inc/spu_hw.inc) (SPU-side) and
[vt_spu.inc](../src/inc/vt_spu.inc) (main-CPU view).

**Table 2.** SPU-only MMIO peripherals (MAME 0.285; live dump)

| SPU range | Role |
| --- | --- |
| `$2100–$2103` | 16-bit timer reload (`$2100–$2101`), control (`$2102`), IRQ ack (`$2103`) |
| `$2204–$22B6` | Hardware 16-bit channel summer (`$2210–$2211` signed output) |
| `$2400–$2404` | ADPCM and synth decoder (`$2404` busy); page `$98` or `$18` |
| `$2800–$2803` | Dual 16-bit signed R-2R stereo DACs (Ch 0 `$2800–$2801`, Ch 1 `$2802–$2803`) |
| `$2810–$2832` | Extended filter/DSP register block (35 bytes) |

Each 16-bit port from `$2205` to `$2803` puts its high byte first (live ROM).
The timer reload is low byte first and negative.
It expires after `65536 − reload` clocks (R14).

Writing `$2206` clears the sum.
Each write to `$2288` or `$22B6` then adds one word (console).
R1 and R14 add four words at once.

Page `$98` decodes ADPCM and page `$18` drives synth voices.
The console confirms the split; R1 and R14 ignore the page.

The ROM clips and doubles the sum in place, so `$2210–$2211` are writable.
ADPCM output is twice the level of R14, which also ignores the second DAC.

The sample timer is the only documented SPU IRQ source (R1).
Set `$2102` bit 0 to start counting and bit 1 to assert SPU `IRQ` (`$FFFE` → `$1FF8`).
Write `$2103` inside the ISR to clear the IRQ before `RTI`.

No SPU-to-main-CPU interrupt is documented; both cores poll shared RAM.
