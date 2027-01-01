# SPU ROM driver

How to prepare ADPCM samples and play audio with the 2 KiB [SPU](spu.md) ROM (`SPU_ROM`).
Mailbox definitions live in [memory.toml](../hwref/memory.toml), decoder fields in [spu.toml](../hwref/regs/spu.toml), and SPU RAM labels in [spu_ram.inc](../disasm/vt369/spu_ram.inc).

## ADPCM sample format

The hardware decoder consumes contiguous **25-byte frames** from flash (`extdata`, relative to `VT_BASE`):

```text
25-byte ADPCM frame in flash:
  Byte 0 (lead):  [7:6] step adj (+2/-1 at nibble 24) | [5:4] filter 0..3 | [3:0] step index
                  ($FF = end of sample; no loop flag)
  Bytes 1..24:    48 packed 4-bit nibbles (low nibble played first)

8-byte decoder state slot in shared RAM (4 channels at VT_SPU_RAM + $00..$1F):
  +0 lead   +1 data byte   +2 volume (b6-0)   +3 prev sample   +4 last sample   +5 nibble pos (0..47)
```

Step-adjustment bits 7–6 and predictor equations are modeled by NintendulatorNRS ([R14]) in [spu.toml](../hwref/regs/spu.toml).

## Starting and triggering playback

Set SPU vectors in shared RAM before releasing reset:

1. Point `VT_SPU_VEC_RESET` to `VT_SPU_ROM_RESET` and `VT_SPU_VEC_NMI` to `VT_SPU_ROM_NOP`.
2. Point `VT_SPU_VEC_IRQ` to `VT_SPU_ROM_IRQ_ADPCM` (4 ADPCM channels) or `VT_SPU_ROM_IRQ_SYNTH` (4 synth voices).
3. Write negative 16-bit timer reload (`VT_SPU_ROM_TMR_LO`/`HI`), per-channel pitch (`timer × (pitch + 1) / 256`) and `VT_SPU_ROM_MODE` (`VT_SPU_OUT_MONO` or `STEREO`).
4. Release reset by writing `VT_SPU_RUN` to `VT_SPU_CTRL`.

To start a sample on channel 0–3:

1. Write the 24-bit flash address to `VT_SPU_ROM_CH_PTR` (4-byte stride).
   Write `$30` (48 nibbles) to slot `+5` to force a fresh frame fetch.
2. Set the channel's bit in `VT_SPU_ROM_TRIG` (rising-edge only; never resets pointers or slots).
3. Poll `VT_SPU_ROM_ACT` for active channels and `VT_SPU_ROM_BUSY` (`1` during IRQ), or stop via `VT_SPU_ROM_STOP`.

## DSP and timer commands

Writing a changed value to `VT_SPU_ROM_CMD` triggers a main-loop register copy:

- **`$80`:** Copies `VT_SPU_ROM_DSP` byte 0 to `SPU_DSP_BASE` and restarts the timer (4× faster if nonzero).
- **Any other value:** Copies the remaining 34 bytes of `VT_SPU_ROM_DSP` to the registers following `SPU_DSP_BASE`.

## Caveats

All details come from the A6Plus on-die ROM dump ([R17]); live audio playback is [open](todo.md).

- **Synth mix bug:** The summer reads four words from `$1848`, skipping ADPCM channel 3 (`$1846`).
- **Synth release bug:** Voices 2–3 track levels at `$1858`/`$1878`, but release modifies `$1848`/`$1858`.
- **Unknown synth format:** Synth voice waveform and slot formats are unverified ([todo](todo.md)).
- **Emulator difference:** NintendulatorNRS ([R14]) defaults to HLE ADPCM, ignoring pitch and skipping sum doubling.

[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
