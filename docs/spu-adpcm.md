# Hardware ADPCM decoder

How the VT369 SPU ADPCM decoder (`SPU_ADPCM_*`) works, and how to encode hardware-ready 25-byte frames.
Both [spu-rom](spu-rom.md) and custom SPU drivers ([spu-core](spu-core.md)) share this hardware block.
Register and slot-offset definitions live in [spu.toml](../hwref/regs/spu.toml).

Slot layout, `SPU_ADPCM_DEC_EN`, nibble increment and `2×` gain are `observed` on A6Plus ([R31]).
The 16-row step table and four filters come from NintendulatorNRS ([R14]) and MAME ([R1], `emulator`).

## Frame and RAM slot layout

Software streams contiguous **25-byte frames** (48 samples each).
The decoder steps one nibble per call through an 8-byte RAM slot:

```text
25-byte ADPCM frame (48 samples):
  Byte 0 (header / LEAD):
    [7:6] half-frame step adjust from nibble 24 (b7: +2, b6: -1)
    [5:4] predictor filter 0..3
    [3:0] base step index 0..15
    ($FF = software end-of-sample sentinel; hardware ignores framing)
  Bytes 1..24 (DATA):
    48 signed 4-bit two's-complement nibbles (0..7 => 0..+7, 8..15 => -8..-1)
    low nibble decoded first (even POS), high nibble second (odd POS)

8-byte decoder state slot in 8 KiB SPU RAM (SPU_ADPCM_ST_* offsets):
  +0 LEAD  current frame header byte (copied from frame byte 0)
  +1 DATA  current compressed byte holding 2 nibbles (frame bytes 1..24)
  +2 VOL   channel volume, bits 6..0 (0..$7F)
  +3 PREV  2-samples-ago decoded 8-bit output y[n-2] (predictor history)
  +4 LAST  1-sample-ago decoded 8-bit output y[n-1] (predictor history)
  +5 POS   next nibble index 0..47 (hardware wraps mod 48 and increments; $30 = frame done)
  +6..+7   unused padding
```

## Decoder and converter reference

Each frame picks one filter (`0..3`), one base step (`0..15`) and a second-half step shift (`+2`/`-1`).
Nibbles `9..15` mirror the negation of nibbles `7..1` (`-row[16 - n]`).

```python
# Model from NintendulatorNRS (R14) / MAME (R1); live silicon (R31) outputs 2x volume gain.
# Each row holds nibbles 0..7 and -8 (nibbles 9..15 mirror -row[16 - n]).
STEP_HALF = (
    (0, 14, 28, 42, 56, 70, 84, 97, -111), (0, 13, 26, 39, 52, 65, 78, 91, -104),
    (0, 11, 21, 32, 43, 54, 64, 75,  -86), (0,  9, 18, 27, 35, 44, 53, 62,  -71),
    (0,  7, 13, 20, 27, 34, 40, 47,  -54), (0,  6, 11, 17, 22, 28, 33, 39,  -44),
    (0,  5,  9, 14, 18, 23, 27, 32,  -36), (0,  4,  8, 11, 15, 19, 23, 26,  -30),
    (0,  3,  6,  9, 12, 15, 17, 20,  -23), (0,  2,  5,  7, 10, 12, 14, 17,  -19),
    (0,  2,  4,  6,  8, 10, 12, 14,  -16), (0,  2,  3,  5,  6,  8, 10, 11,  -13),
    (0,  1,  2,  4,  5,  6,  7,  9,  -10), (0,  1,  2,  3,  4,  5,  6,  7,   -8),
    (0,  1,  2,  3,  3,  4,  5,  6,   -7), (0,  1,  1,  2,  3,  4,  4,  5,   -6),
)

def adpcm_step(idx, nib):
    row = STEP_HALF[idx & 0xF]
    return row[nib] if nib <= 8 else -row[16 - nib]

def s8(v):
    return ((v + 128) & 0xFF) - 128

def predict(flt, p1, p2):
    return (0, p1, 2 * p1 - p2, p1 - (p2 >> 1))[flt]

def decode_nibble(slot):  # slot = bytearray(6): [LEAD, DATA, VOL, PREV, LAST, POS]
    pos = slot[5] % 48
    nib = (slot[1] >> (4 if pos & 1 else 0)) & 0xF
    lead = slot[0]
    idx = (lead & 0xF) - (1 if pos >= 24 and (lead & 0x40) else 0) \
                       + (2 if pos >= 24 and (lead & 0x80) else 0)
    out = s8(adpcm_step(idx, nib) + predict((lead >> 4) & 3, s8(slot[4]), s8(slot[3])))
    slot[3], slot[4], slot[5] = slot[4], out & 0xFF, pos + 1
    return out * (slot[2] & 0x7F)  # silicon (R31) returned 2 * this value

def encode_frame(pcm48, prev=0, last=0):  # 48 signed 8-bit samples -> 25 bytes, (prev, last)
    best = None
    for lead in range(0xFF):  # $FF is reserved as end-of-sample sentinel
        flt, base, adj_hi, adj_lo = (lead >> 4) & 3, lead & 0xF, lead & 0x80, lead & 0x40
        p2, p1, err, nibs = prev, last, 0, []
        for pos, target in enumerate(pcm48):
            idx = base - (1 if pos >= 24 and adj_lo else 0) + (2 if pos >= 24 and adj_hi else 0)
            pred = predict(flt, p1, p2)
            n = min(range(16), key=lambda k: (s8(adpcm_step(idx, k) + pred) - target) ** 2)
            out = s8(adpcm_step(idx, n) + pred)
            err += (out - target) ** 2
            p2, p1 = p1, out
            nibs.append(n)
        if best is None or err < best[0]:
            body = bytes(nibs[i] | (nibs[i + 1] << 4) for i in range(0, 48, 2))
            best = (err, bytes([lead]) + body, p2, p1)
    return best[1], best[2], best[3]  # append b"\xFF" after the final frame
```

## Driving the decoder from SPU code

Pack `SPU_ADPCM_DEC_EN` (`$80`) with the 256-byte SPU RAM page (`$00–$1F`) into `SPU_ADPCM_ADDR_HI`.
Write the slot's low byte to `SPU_ADPCM_ADDR_LO` to start, poll `SPU_ADPCM_STAT` until zero, then read `SPU_ADPCM_RES_HI`/`LO`:

```asm
; Decode one nibble from an 8-byte slot at $1800 and store little-endian output at $1840.
    lda #(SPU_ADPCM_DEC_EN | $18) ; $98: bit 7 must be 1 for ADPCM on silicon
    sta SPU_ADPCM_ADDR_HI
    lda #$00                      ; low byte triggers hardware decode
    sta SPU_ADPCM_ADDR_LO
@wait:
    lda SPU_ADPCM_STAT
    bne @wait
    lda SPU_ADPCM_RES_HI          ; big-endian hardware result -> LE word for summer
    sta $1841
    lda SPU_ADPCM_RES_LO
    sta $1840
```

## Caveats

- **2× silicon gain:** On A6Plus ([R31]), `filter=1, step=0, nibble=1, volume=$40` returned `$0700` (twice [R14]'s `$0380`).
  Full silicon verification of all 16 step rows and four filters remains [open](todo.md).
- **Mode bits:** Clearing `SPU_ADPCM_DEC_EN` (`$18`) left the ADPCM slot untouched and returned `0` ([R31]).
  `SPU_ADPCM_ADDR_HI` bits 6–5 remain `unconfirmed` ([todo](todo.md)).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R31]: ../hwref/sources.toml "A6Plus console run: SPU timer, summer, ADPCM"
