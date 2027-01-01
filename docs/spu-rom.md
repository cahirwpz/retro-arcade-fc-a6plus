# SPU ROM driver

How to prepare ADPCM samples and play audio using the stock 2 KiB [SPU](spu.md) ROM (`SPU_ROM`).
Main-CPU mailbox equates come from [memory.toml](../hwref/memory.toml); SPU RAM labels live in [disasm/vt369/spu_ram.inc](../disasm/vt369/spu_ram.inc).
Details come from the live on-die ROM dump (`0x000–0x7FF`); playback is untested on hardware.

## ADPCM sample format

The hardware decoder expects contiguous **25-byte frames** stored in flash (`extdata`, relative to `VT_BASE`):

- **Byte 0 (lead):** Bits 3–0 set step index; bits 5–4 pick predictor filter 0–3.
  Bits 7–6 adjust the step (`+2` or `-1`) starting at nibble 24 (R14).
- **Bytes 1–24 (payload):** 48 packed 4-bit nibbles, low nibble played first.
- **End marker:** A lead byte of `$FF` stops playback; the driver has no loop flag.

Each channel also uses an 8-byte decoder state slot in shared RAM (`$4800–$481F`).
Exact slot byte offsets and predictor equations live in [spu_hw.inc](../src/inc/spu_hw.inc).

## Starting and triggering playback

The main CPU selects a mode by setting SPU vectors in shared RAM before releasing reset:

1. Point `VT_SPU_VEC_RESET` to `VT_SPU_ROM_RESET` and `VT_SPU_VEC_NMI` to `VT_SPU_ROM_NOP`.
2. Point `VT_SPU_VEC_IRQ` to `VT_SPU_ROM_IRQ_ADPCM` (4 ADPCM channels) or `VT_SPU_ROM_IRQ_SYNTH` (4 synth voices).
3. Write negative 16-bit timer reload (`VT_SPU_ROM_TMR_LO`/`HI`), per-channel pitch (`timer × (pitch + 1) / 256`) and `VT_SPU_ROM_MODE` (`VT_SPU_OUT_MONO` or `STEREO`).
4. Release reset by writing `VT_SPU_RUN` to `VT_SPU_CTRL`.

To play a sample on channel 0–3:

1. Write the 24-bit flash address to `VT_SPU_ROM_CH_PTR` (stride 4) and set slot `+5` to `$30`.
2. Raise the channel's bit in `VT_SPU_ROM_TRIG` (acts on rising edge only; never resets pointers or slots).
3. Check `VT_SPU_ROM_ACT` for active channels and `VT_SPU_ROM_BUSY` (`1` while IRQ runs), or set `VT_SPU_ROM_STOP`.

## DSP and timer commands

Writing a new value to `VT_SPU_ROM_CMD` triggers a main-loop update:

- **`$80`:** Copies byte 0 of `VT_SPU_ROM_DSP` to `SPU_DSP_BASE` and restarts timer (4× faster if nonzero).
- **Any other value:** Copies the remaining 34 bytes of `VT_SPU_ROM_DSP` to the registers after it.

## Unclear behavior

- **Synth mix:** The summer reads four words from `$1848`, skipping ADPCM channel 3 at `$1846` (silent).
- **Synth release:** Voices 2–3 track levels at `$1858`/`$1878`, but release edits `$1848`/`$1858` (ROM bug).
- **Synth voices:** Their waveform format is unknown ([todo](todo.md)).
- **Emulator caveat:** R14 plays ADPCM via HLE by default, ignoring pitch and not doubling the sum.
