# SPU ROM driver

How to call the prebuilt 2 KiB on-die [SPU](spu.md) ROM (`SPU_ROM`) from the main CPU.
It plays four **one-shot** ADPCM streams ([spu-adpcm](spu-adpcm.md)) from `VT_BASE`-relative `extdata` flash (`dump`, A6Plus ROM [R17]).

Output is mono or hard-panned stereo (`Ch 0–1 → DAC0`, `Ch 2–3 → DAC1`), with live volume and pitch.
There is no looping or SPU-to-CPU IRQ; this driver's live audio remains [open](todo.md).

## Shared-RAM mailbox API

All symbols live in `VT_SPU_RAM` ([memory.toml](../hwref/memory.toml), [spu_ram.inc](../disasm/vt369/spu_ram.inc)).

**Table 1.** Stock `SPU_ROM` mailbox map in `VT_SPU_RAM` (`dump`, [R17])

| Offset | Symbol | Layout | Dir | Role and reset behavior |
| --- | --- | --- | --- | --- |
| `+$00..$1F` | *(ADPCM slots)* | `ch*8 + {0..5}` | R/W | `+0/+1` SPU bytes; CPU sets `+2` vol, `+3/+4` history (`0`), `+5` pos (`$30`) |
| `+$40..$47` | *(sample out)* | `ch*2`, LE s16 | R/W | Summed sample words; reset zeroes, **held on stop/end** |
| `+$60..$6E` | `VT_SPU_ROM_CH_PTR` | `ch*4 + {0..2}` | R/W | Four **3-byte** flash pointers (**never write `+3`**) |
| `+$67` | `VT_SPU_ROM_BUSY` | 1 B (`0`/`1`) | SPU→CPU | `1` while IRQ decodes channels (Ch 1 `+3`) |
| `+$6B`, `+$6F` | `VT_SPU_ROM_TMR_LO`/`HI` | 2 B (split) | CPU→SPU | Negative 16-bit timer reload (Ch 2/3 `+3`) |
| `+$8A..$8D` | `VT_SPU_ROM_PITCH` | 4× 1 B | CPU→SPU | `f_timer × (pitch + 1) / 256`; **reset sets `$FF`** |
| `+$A4` | `VT_SPU_ROM_TRIG` | 1 B mask | CPU→SPU | Rising-edge (`0→1`) start bits (`VT_SPU_CH0_MASK`–`CH3_MASK`) |
| `+$A5` | `VT_SPU_ROM_ACT` | 1 B mask | R/W | Active channels (set on `TRIG`, cleared on `STOP`/`$FF`) |
| `+$A6` | `VT_SPU_ROM_STOP` | 1 B mask | CPU→SPU | Level-sensitive stop bits (`1` halts on next IRQ) |
| `+$AB` | `VT_SPU_ROM_CMD` | 1 B | CPU→SPU | Acts on change (reset zeroes; unused in dumps) |
| `+$AC` | `VT_SPU_ROM_MODE` | 1 B | CPU→SPU | `VT_SPU_OUT_MONO` or `STEREO`; **reset sets `$00`** |
| `+$AD..$CF` | `VT_SPU_ROM_DSP` | 35 B | CPU→SPU | Payload for `SPU_DSP_BASE` (unused in dumps) |
| `+$100..$2FF` | *(cleared RAM)* | 512 B | SPU | Zeroed by `srom_reset`; otherwise unused |
| `+$7F8..$7FD` | `VT_SPU_VEC_*` | 3× 2 B | CPU→SPU | IRQ, NMI, RESET; `+$7F4..$7FF` copies `VT_SPU_ROM_IMAGE` |

## Channel lifecycle and handshakes

```mermaid
stateDiagram-v2
  [*] --> Reset : VT_SPU_RUN
  Reset --> Idle : srom_reset sets MODE=0, PITCH=$FF
  Idle --> Active : TRIG 0->1 (SPU sets ACT=1)
  Active --> Active : timer IRQ + phase carry (decode nibble)
  Active --> Idle : STOP=1 or frame lead=$FF (ACT=0, sample held)
```

1. Hold `VT_SPU_HOLD_RESET`, zero `TRIG`/`ACT`/`STOP`/`BUSY`, `$4840–$4847` and **pre-zero `VT_SPU_ROM_PITCH`**.
2. Write `VT_SPU_ROM_TMR_LO`/`HI` and copy 12 bytes from `VT_SPU_ROM_IMAGE` to `VT_SPU_RAM + $7F4`.
3. Write `VT_SPU_RUN` to `VT_SPU_CTRL`, then **poll `VT_SPU_ROM_PITCH` until `$FF`** before setting `MODE` or pitches.

Start and stop handshakes match `SPU_ROM` ([R17]) and a caller on VT389 `rtvgc300` ([R21]).
Update volume (`VT_SPU_RAM + $02 + ch*8`) or pitch (`VT_SPU_ROM_PITCH + ch`) live with single-byte writes.
Poll `VT_SPU_ROM_ACT` for `0` to detect `$FF` end-of-sample, then zero `VT_SPU_RAM + $40 + ch*2`.

```asm
; Start channel 0 (volume $3F, 3-byte flash offset in sample_ptr[0..2])
    lda sample_ptr+0
    sta VT_SPU_ROM_CH_PTR+0
    lda sample_ptr+1
    sta VT_SPU_ROM_CH_PTR+1
    lda sample_ptr+2
    sta VT_SPU_ROM_CH_PTR+2     ; never write byte +3 (overlaps BUSY/TMR on Ch 1-3)
    lda #$3F
    sta VT_SPU_RAM+2            ; slot +2: volume (0..$7F, live writable)
    lda #$00
    sta VT_SPU_RAM+3            ; slot +3: clear 2-samples-ago history
    sta VT_SPU_RAM+4            ; slot +4: clear 1-sample-ago history
    lda #$30
    sta VT_SPU_RAM+5            ; slot +5: 48 -> fetch fresh 25-byte frame
    lda #VT_SPU_CH0_MASK
    sta VT_SPU_ROM_TRIG
@wait_start:
    lda VT_SPU_ROM_ACT
    and #VT_SPU_CH0_MASK
    beq @wait_start
    lda #$00
    sta VT_SPU_ROM_TRIG         ; clear so next start sees a rising edge

; Stop channel 0 and clear its held sample word to prevent a DC offset
    lda #VT_SPU_CH0_MASK
    sta VT_SPU_ROM_STOP
@wait_stop:
    lda VT_SPU_ROM_ACT
    and #VT_SPU_CH0_MASK
    bne @wait_stop
    lda #$00
    sta VT_SPU_ROM_STOP         ; clear so channel 0 can play again
    sta VT_SPU_RAM+$40          ; zero held low byte of channel 0 output
    sta VT_SPU_RAM+$41          ; zero held high byte of channel 0 output
```

## Caveats

- **Unused ROM paths:** No studied dump calls `VT_SPU_ROM_CMD` or `VT_SPU_ROM_IRQ_SYNTH`.
  `$80` writes `DSP[0]` and restarts the timer (4× if nonzero); other values copy `DSP[1..34]`.
- **Synth bugs:** Synth mode skips ADPCM ch 3 (`$1846`) and writes wrong release addresses (`$1848`/`$1858`).
  Synth-only slots (`+$28..$3C`, `+$48..$5C`, `+$78..$7C`, `+$A0..$A3`, `+$A7..$A9`, `+$D0..$DB` in [spu_ram.inc](../disasm/vt369/spu_ram.inc)) are unverified ([todo](todo.md)).
- **Coarse low pitch:** 8-bit linear pitch loses tuning precision two or more octaves below `f_timer`.
- **Emulator difference:** NintendulatorNRS ([R14]) defaults to HLE ADPCM, ignoring pitch and skipping sum doubling.

[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
