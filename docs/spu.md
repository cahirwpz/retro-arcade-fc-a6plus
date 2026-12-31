# VT3xx SPU (sound CPU)

Architecture of the VT369 sound coprocessor (`vt3xx_spu`) and its 2 KiB ROM.
It occupies `0x000–0x7FF` of the 4 KiB [on-die ROM](boot.md#stage-0-on-die-boot-rom).
System firmware holds it in reset (`$4162=$00`); no ROM bytes are committed.

## Memory regions and isolation

MAME 0.285 models `:soc:soundcpu` as a 21.48 MHz 6502 core (`12×` main CPU, R1/R3).
R14 runs it at 10.74 MHz.

The core adds `phx`/`phy`/`plx`/`ply`, `vtadcx`, `vtsetdbk`, `vtgetdbk` and
`vtldabank` for 24-bit flash reads.
R1 swaps `plx` (`$34`) and `ply` (`$3C`); the live ROM interrupt handler matches R14.

The SPU bus is isolated from main-CPU RAM, WRAM, PPU, APU, UART and SD/SPI.

Shared RAM (`$1800–$1FFF` ↔ `$4800–$4FFF`) bridges the two cores.
R14 also maps GPIO port B (`$4148–$414B`) at SPU `$2114–$2117`.
Main-CPU `$4162` controls SPU reset (`$0D` run, `$00` reset in R1).

**Table 1.** VT3xx SPU memory regions (MAME 0.285; live dump)

| SPU range | Main CPU | Role |
| --- | --- | --- |
| `$0000–$17FF` | — | Private SPU RAM (6 KiB R1, R14; 2 KiB `$0000–$07FF` R3) |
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
| `$2400–$2404` | VT369 ADPCM and envelope-synth decoder (`$2404` busy) |
| `$2800–$2803` | Dual 16-bit signed R-2R stereo DACs (Ch 0 `$2800–$2801`, Ch 1 `$2802–$2803`) |
| `$2810–$2832` | Extended filter/DSP register block (35 bytes) |

Each 16-bit port from `$2205` to `$2803` puts its high byte first (live ROM).
The timer reload is low byte first and negative.
It expires after `65536 − reload` clocks (R14).

The sample timer is the only documented SPU IRQ source (R1).
Set `$2102` bit 0 to start counting and bit 1 to assert SPU `IRQ` (`$FFFE` → `$1FF8`).
Write `$2103` inside the ISR to clear the IRQ before `RTI`.

No SPU-to-main-CPU interrupt is documented; both cores poll shared RAM.

## Built-in firmware (`$4000–$46C9`)

Disassembly via MAME ([SPU recipe](../disasm/README.md#vt3xx-spu-disassembly-mame))
shows a dispatch table at `$4000–$400D`.
It maps Reset (`$4008`), Mode 1 (`$4004`) and Mode 2 IRQ (`$400C`).

**Table 3.** Stock ROM software mailbox (`$1800–$18FF` SPU / `$4800–$48FF` main CPU)

| SPU addr | Role (software convention in live ROM dump) |
| --- | --- |
| `$1860–$186E` | 4 × 24-bit flash pointers (4-byte stride) |
| `$188A–$188D` | 4 × 8-bit fractional pitch steps |
| `$18A4–$18A6` | Trigger, active and stop bitmasks (Ch 0–3) |
| `$18AC` | Output mode (`$00` mono; nonzero 2+2 stereo) |
| `$186B`, `$186F` | Negative 16-bit timer reload (`$2100–$2101`) |
| `$18AB`, `$18AD–$18CF` | Command toggle and 35-byte `$2810–$2832` payload |
