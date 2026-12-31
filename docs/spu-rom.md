# SPU ROM driver

The stock sound driver in the 2 KiB [SPU](spu.md) ROM (`$4000–$47FF`).
It occupies `0x000–0x7FF` of the 4 KiB [on-die ROM](boot.md#stage-0-on-die-boot-rom).
Everything here is read from the live dump's code and untested on the console.

Labels live in [spu_rom.info](../disasm/spu_rom.info).
RAM names live in [spu_ram.inc](../disasm/spu_ram.inc).
No ROM bytes are committed.

## Starting the driver

The main CPU picks a mode by writing vectors into shared RAM.
It then sets the mailbox and writes `$4162=$0D`.

**Table 1.** Entry points (table at `$4000`)

| Vector | Value | Role |
| --- | --- | --- |
| `$4FFC` | `$45E2` | Reset: clear zero page and `$1900–$1AFF`, start the timer |
| `$4FF8` | `$40AE` | ADPCM mode: four channels, mono or stereo |
| `$4FF8` | `$430D` | Synth mode: four synth voices and one ADPCM channel |
| `$4FFA` | `$45E0` | Unused `NMI`: `NOP`, `RTI` |

## Mailbox

**Table 2.** Main mailbox fields (`$1800–$18FF` SPU, `$4800–$48FF` main CPU)

| SPU address | Role |
| --- | --- |
| `$1800–$181F` | Four 8-byte ADPCM decoder slots; set position (`+5`) to `$30` to start |
| `$1860–$186E` | Four 24-bit flash pointers (4-byte stride), advanced in place |
| `$1867` | 1 while the interrupt handler runs |
| `$186B`, `$186F` | Negative 16-bit timer reload |
| `$188A–$188D` | Pitch: rate is timer × (value + 1) / 256 |
| `$18A4–$18A6` | ADPCM start, active and stop bits |
| `$18A7–$18A8` | Synth start and active bits |
| `$18AB` | Command, handled when it changes |
| `$18AC` | ADPCM mode output: 0 mono, nonzero stereo |
| `$18AD–$18CF` | 35 bytes for `$2810–$2832` |

A start bit acts on its rising edge.
It does not reset the pointer or decoder slot.
A frame lead byte of `$FF` ends the sample; the driver has no loop flag.

Command `$80` copies `$18AD` to `$2810` and restarts the timer.
A nonzero value makes the timer four times faster.
Any other new command loads `$2811–$2832`.

## Unclear behavior

- **Stereo:** DAC 0 sums from `$1840` and DAC 1 from `$1844`.
  A four-word sum puts all four channels in DAC 0.
  The ROM waits less there, so it may read a two-word sum.
- **Synth mix:** the sum starts at `$1848`, after the ADPCM sample at `$1846`.
  With a four-word sum, that channel is silent.
- **Synth release:** voices 2 and 3 use levels `$1858` and `$1878`.
  The release code changes `$1848` and `$1858` instead, probably a ROM bug.
- **Synth voices:** their waveform format is unknown.

R14 plays ADPCM mode without running this ROM by default.
That path ignores pitch and does not double the sum.
