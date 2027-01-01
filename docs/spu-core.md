# Programming the SPU core

How to assemble, link and run custom audio code on the VT369 sound coprocessor (`vt3xx_spu`).
Register and instruction definitions live in [spu.toml](../hwref/regs/spu.toml) and [spu_isa.toml](../hwref/spu_isa.toml).
For the Main-CPU boot bridge see [spu](spu.md); for hardware ADPCM see [spu-adpcm](spu-adpcm.md).

## Memory map and clock

The SPU core runs at **10.74 MHz** (`observed` [R31]: one timer tick equals one SPU cycle).
That gives about **1,342 cycles per sample at 8 kHz** and **671 at 16 kHz**.

- **Private RAM (`SPU_PRIV_RAM`, 6 KiB):** Zero page, stack (`$0100`) and SPU-only code or buffers (`observed` [R30]).
- **Shared RAM (`SPU_SHARED_RAM`, 2 KiB):** `$1800–$1FF7` usable by both cores; `$1FF8–$1FFF` holds vectors.
- **On-die ROM (`SPU_ROM`, 2 KiB):** Readable at `$4000–$47FF` (mirrored to main CPU at `VT_SPU_ROM_IMAGE`).
- **24-bit flash (`extdata`):** Read-only external flash starting at `VT_BASE`: `(VT_BASE << 13) + (dbk << 16) + addr` (`observed` [R30]).

## Toolchain, linking and ISA extensions

Assemble SPU code as plain 6502 (`ca65 --cpu 6502`) using macros from [spu_isa.toml](../hwref/spu_isa.toml).
Never pass `--cpu 65C02`: VT3xx remaps `phx`/`phy`/`plx`/`ply` and assigns `$5A`/`$7A` to the data bank.

Link a flat binary for `$1800–$1FF7` and `.incbin` it in the main ROM.
Extensions add `spu_bra`, stack X/Y ops, `spu_adcx` and `extdata` reads (`spu_setdbk`, `spu_getdbk`, `spu_ldabank_*`).
Tight loops run slightly faster than on 6502 (7 cycles vs. 8, `observed` [R31]).

```text
# Minimal ld65 layout for a flat SPU shared-RAM payload (.incbin in main ROM)
MEMORY { SPURAM: start = $1800, size = $07F8, type = rw, file = %O; }
SEGMENTS { CODE: load = SPURAM, type = ro; }
```

## Timer IRQ, summer and direct DACs

The SPU-private 10.74 MHz timer is the only documented SPU IRQ source (MAME [R1]).
Load `65536 − N` low byte first (NintendulatorNRS [R14]).
Reloads: `$FAC2` (8 kHz), `$FD00` (14 kHz, VT389 [R21]) and `$FD61` (16 kHz, [R19], [R20]).

All 16-bit audio ports are **big-endian**; the low-byte write triggers or latches.
Custom drivers can bypass ADPCM and the summer (`240in1ar` [R19], `36pcase` [R20]).
Write signed 16-bit PCM directly to `SPU_DAC0_*` and `SPU_DAC1_*`.

When using the hardware summer (`denv150` [R22]), clear `SPU_ADD_CFG0`/`CFG1` at reset and zero inactive channel words.
Set `SPU_ADD_ADDR_HI` (page `$00–$1F`) and write `SPU_ADD_ADDR_LO` to reset the accumulator.
Strobe `SPU_ADD_TRIG0` for word 0, then `SPU_ADD_TRIG1` once per extra contiguous word.

```asm
; SPU reset: silence DACs, init summer, start 16 kHz timer (~671 cycles/IRQ).
spu_reset:
    sei
    cld
    ldx #$FF
    txs
    lda #$00
    sta SPU_ADD_CFG0
    sta SPU_ADD_CFG1
    sta SPU_DAC0_HI
    sta SPU_DAC0_LO
    sta SPU_DAC1_HI
    sta SPU_DAC1_LO
    lda #$18
    sta SPU_ADD_ADDR_HI         ; summer input page ($1800-$18FF)
    lda #$61                    ; $FD61 = 16 kHz at 10.74 MHz
    sta SPU_TMR_LO
    lda #$FD
    sta SPU_TMR_HI
    sta SPU_TMR_ACK
    lda #(SPU_TMR_EN | SPU_TMR_IRQ_EN)
    sta SPU_TMR_CTRL
    cli
@loop:
    jmp @loop                   ; poll shared RAM mailbox here

; Read 24-bit extdata byte at (bank << 16) + (ptr_lo/hi) + Y:
;   lda bank / spu_setdbk / spu_ldabank_idy ptr_lo

; Timer IRQ: save extended state, sum 4 words at $1840, write stereo DACs.
; For raw PCM/synth without the summer, write signed 16-bit PCM straight to SPU_DAC0/1.
spu_irq:
    pha
    spu_phx
    spu_phy
    spu_getdbk
    pha
    sta SPU_TMR_ACK             ; acknowledge timer IRQ
    lda #$40                    ; $1840 (4 contiguous little-endian words)
    sta SPU_ADD_ADDR_LO         ; low-byte write resets the accumulator
    sta SPU_ADD_TRIG0           ; add word 0
    sta SPU_ADD_TRIG1           ; add word 1
    sta SPU_ADD_TRIG1           ; add word 2
    sta SPU_ADD_TRIG1           ; add word 3
    lda SPU_ADD_RES_HI
    sta SPU_DAC0_HI
    sta SPU_DAC1_HI
    lda SPU_ADD_RES_LO
    sta SPU_DAC0_LO             ; low-byte write latches DAC0
    sta SPU_DAC1_LO             ; low-byte write latches DAC1
    pla
    spu_setdbk
    spu_ply
    spu_plx
    pla
    rti
```

## Caveats

All commercial SPU dumps (`[R19]`–`[R22]`) use only registers in [spu.toml](../hwref/regs/spu.toml) (zero unlisted ports).
Console runs ([R30], [R31]) diverge from [R1], NESdev ([R3]) and [R14]:

- **Open checks:** Live DAC audio, `extdata` bank-end wrap ([R14]) vs. carry ([R1]) and `spu_ldabank_aby` ([todo](todo.md)).
- **Clock and maps:** [R1] assumes 21.48 MHz; [R3] lists 2 KiB RAM and 4 KiB ROM.
  [R14] mirrors `VT_GPIO_B_*` at `SPU_GPIO_B_*`.
- **Opcodes:** [R1] and [R14] treat `$80` (`spu_bra`) as a 2-byte `NOP`; [R1] swaps `plx`/`ply`.
- **Audio blocks:** [R1] and [R14] sum four words per strobe; [R14] ignores `SPU_DAC1_*`.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R22]: ../hwref/sources.toml "denv150 reference flash dump"
[R30]: ../hwref/sources.toml "A6Plus console run: SPU boot and RAM"
[R31]: ../hwref/sources.toml "A6Plus console run: SPU timer, summer, ADPCM"
