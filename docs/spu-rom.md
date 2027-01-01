# SPU ROM driver

How to prepare ADPCM samples and call the 2 KiB on-die [SPU](spu.md) ROM (`SPU_ROM`).
The ROM exposes a software mailbox API inside `VT_SPU_RAM` ([memory.toml](../hwref/memory.toml), [spu_ram.inc](../disasm/vt369/spu_ram.inc)).
Decoder fields live in [spu.toml](../hwref/regs/spu.toml).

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

## Shared-RAM mailbox API

All addresses below sit in `VT_SPU_RAM` (SPU `SPU_SHARED_RAM`; `dump`, A6Plus on-die ROM [R17]).

**Table 1.** Stock `SPU_ROM` mailbox registers (`dump`, [R17])

| Symbol | Dir | Role |
| --- | --- | --- |
| `VT_SPU_RAM+$00..$1F` | R/W | Four 8-byte ADPCM slots (`+2` volume, `+3/+4` prev/last, `+5` pos) |
| `VT_SPU_ROM_CH_PTR` | R/W | Four 24-bit flash pointers (4-byte stride; SPU advances in place) |
| `VT_SPU_ROM_BUSY` | SPU→CPU | `1` while the timer IRQ runs; poll `0` before editing active slots |
| `VT_SPU_ROM_TMR_LO`/`HI` | CPU→SPU | Negative 16-bit timer reload, read on reset and `$80` command |
| `VT_SPU_ROM_PITCH` | CPU→SPU | 4× pitch (`timer × (pitch + 1) / 256`); reset overwrites to `$FF` |
| `VT_SPU_ROM_TRIG` | CPU→SPU | Rising-edge channel start bits (`VT_SPU_CH0_MASK`–`CH3_MASK`) |
| `VT_SPU_ROM_ACT` | SPU→CPU | Active channel bitmask; acknowledges start and stop |
| `VT_SPU_ROM_STOP` | CPU→SPU | Level-sensitive channel stop bits |
| `VT_SPU_ROM_MODE` | CPU→SPU | `VT_SPU_OUT_MONO` or `STEREO`; reset overwrites to mono |
| `VT_SPU_ROM_CMD`/`DSP` | CPU→SPU | Main-loop command byte and 35-byte `SPU_DSP_BASE` payload |

## Boot and playback handshake

1. Hold `VT_SPU_HOLD_RESET`, clear `TRIG`/`ACT`/`STOP`/`BUSY`, and write `VT_SPU_ROM_TMR_LO`/`HI`.
2. Point `VT_SPU_VEC_RESET` to `VT_SPU_ROM_RESET`, `VEC_NMI` to `ROM_NOP`, and `VEC_IRQ` to `ROM_IRQ_ADPCM` or `ROM_IRQ_SYNTH`.
   (Copying 12 bytes from `VT_SPU_ROM_IMAGE` to `VT_SPU_RAM + $7F4` fills ADPCM vectors in one loop.)
3. Release reset by writing `VT_SPU_RUN` to `VT_SPU_CTRL`.
4. **After** reset completes, write `VT_SPU_ROM_MODE` and `VT_SPU_ROM_PITCH` (`srom_reset` resets them to mono and `$FF`).

`TRIG` is rising-edge and `STOP` is level-sensitive; poll `ACT` and clear each back to `0`.
This handshake matches `SPU_ROM` ([R17]) and a caller on VT389 `rtvgc300` ([R21]):

```asm
; Start channel 0 (volume $3F, 24-bit flash offset in sample_ptr[0..2])
    lda sample_ptr+0
    sta VT_SPU_ROM_CH_PTR+0
    lda sample_ptr+1
    sta VT_SPU_ROM_CH_PTR+1
    lda sample_ptr+2
    sta VT_SPU_ROM_CH_PTR+2
    lda #$3F
    sta VT_SPU_RAM+2            ; slot +2: volume (0..$7F)
    lda #$00
    sta VT_SPU_RAM+3            ; slot +3: prev sample = 0
    sta VT_SPU_RAM+4            ; slot +4: last sample = 0
    lda #$30
    sta VT_SPU_RAM+5            ; slot +5: 48 -> force fresh frame fetch
    lda #VT_SPU_CH0_MASK
    sta VT_SPU_ROM_TRIG
@wait_start:
    lda VT_SPU_ROM_ACT
    and #VT_SPU_CH0_MASK
    beq @wait_start
    lda #$00
    sta VT_SPU_ROM_TRIG         ; clear so next start sees a rising edge

; Stop channel 0
    lda #VT_SPU_CH0_MASK
    sta VT_SPU_ROM_STOP
@wait_stop:
    lda VT_SPU_ROM_ACT
    and #VT_SPU_CH0_MASK
    bne @wait_stop
    lda #$00
    sta VT_SPU_ROM_STOP         ; clear so channel 0 can play again
```

## DSP and timer commands

Writing a new value to `VT_SPU_ROM_CMD` triggers a main-loop register copy:

- **`$80`:** Copies `VT_SPU_ROM_DSP` byte 0 to `SPU_DSP_BASE` and restarts the timer (4× faster if nonzero).
- **Any other value:** Copies bytes 1–34 of `VT_SPU_ROM_DSP` to the registers after `SPU_DSP_BASE`.

## Caveats

All details come from the on-die ROM dump ([R17]); live audio playback is [open](todo.md).

- **Unused ROM paths:** No studied dump calls `VT_SPU_ROM_CMD`, `SPU_DSP_BASE` or `VT_SPU_ROM_IRQ_SYNTH`; only ADPCM appears.
- **Synth mix bug:** The summer reads four words from `$1848`, skipping ADPCM channel 3 (`$1846`).
- **Synth release bug:** Voices 2–3 track levels at `$1858`/`$1878`, but release modifies `$1848`/`$1858`.
- **Unknown synth format:** Synth voice waveform and slot formats are unverified ([todo](todo.md)).
- **Emulator difference:** NintendulatorNRS ([R14]) defaults to HLE ADPCM, ignoring pitch and skipping sum doubling.

[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
