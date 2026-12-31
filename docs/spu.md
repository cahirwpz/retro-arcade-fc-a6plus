# VT3xx SPU (sound CPU)

Architecture of the VT369 sound coprocessor (`vt3xx_spu`) and its 2 KiB ROM.
It occupies `0x000–0x7FF` of the 4 KiB [on-die ROM](boot.md#stage-0-on-die-boot-rom).
System firmware leaves the SPU unused; no raw ROM bytes are committed.

## Hardware overview

MAME 0.285 models `:soc:soundcpu` as a 21.48 MHz 6502 core (`12×` main CPU, R1/R3).
It adds `phx`/`phy`/`plx`/`ply`, `vtadcx`, `vtsetdbk`, `vtgetdbk` and
`vtldabank` for 24-bit flash reads.

**Table 1.** VT3xx SPU memory map and peripherals (MAME 0.285; live dump)

| SPU range | Main CPU | Role |
| --- | --- | --- |
| `$0000–$17FF` | — | Private SPU RAM (6 KiB in R1; 2 KiB `$0000–$07FF` in R3) |
| `$1800–$1FFF` | `$4800–$4FFF` | 2 KiB shared mailbox and channel RAM |
| `$2100–$2103` | — | 16-bit sample timer (`$2100–$2101`), enable (`$2102`), ack (`$2103`) |
| `$2204–$22B6` | — | Hardware 16-bit channel summer (`$2210–$2211` signed output) |
| `$2400–$2404` | — | VT369 ADPCM and envelope-synth decoder (`$2404` busy) |
| `$2800–$2803` | — | Dual 16-bit signed R-2R DACs (L `$2800–$2801`, R `$2802–$2803`) |
| `$2810–$2832` | — | Extended filter or DSP registers written via mailbox |
| `$4000–$47FF` | `$1000–$17FF` | On-die 2 KiB SPU ROM (`$4000–$46C9` code; R3 lists 4 KiB) |
| `extdata` 24-bit | SPI NOR | Read-only 16 MiB sample bus (`vtsetdbk`/`vtldabank`) |

## Built-in firmware (`$4000–$46C9`)

Disassembly via MAME ([SPU recipe](../disasm/README.md#vt3xx-spu-disassembly-mame))
shows three vectors at `$4000–$400D`:

- **`$4008 -> $45E2` (Reset):** Clears RAM, arms timer `$2100–$2102` and
  polls `$18AB` for `$2810–$2832` and timer-rate updates.
- **`$4004 -> $40AE` (Mode 1):** Decodes 4 ADPCM channels (`$2400`), sums
  via `$2205–$22B6` and outputs mono or stereo.
- **`$400C -> $430D` (Mode 2 IRQ):** Runs 4 envelope-synth channels plus
  1 ADPCM channel and outputs mono.

**Table 2.** Shared mailbox layout (`$1800–$18FF` SPU / `$4800–$48FF` main CPU)

| SPU addr | Role (observed in live ROM dump) |
| --- | --- |
| `$1860–$186E` | 4 × 24-bit flash pointers (4-byte stride per channel) |
| `$188A–$188D` | 4 × 8-bit fractional pitch steps (added to `$58–$5B`) |
| `$18A4–$18A6` | Trigger, active and stop bitmasks for channels 0–3 |
| `$18AC` | Output mode (`$00` = mono; nonzero = Ch 0–1 L, Ch 2–3 R) |
| `$186B`, `$186F` | Initial 16-bit timer period loaded into `$2100–$2101` |
| `$18AB`, `$18AD–$18CF` | Command toggle and 35-byte payload for `$2810–$2832` |

## ProTracker `.MOD` feasibility

Mode 1 mixes 4 flash-streamed channels in 2+2 stereo, matching Amiga panning.
However, it requires VT369 ADPCM with no raw 8-bit PCM or loop points.
It also uses coarse 8-bit pitch steps and lacks per-channel volume.

The SPU hardware (21.48 MHz, 6 KiB RAM, stereo DACs) suits a custom
ProTracker mixer.
The stock ROM has no `JMP` hook into RAM.
Custom SPU code depends on remapping boot vectors via `$4162`/`$411E`
(untested; see [todo](todo.md)).
