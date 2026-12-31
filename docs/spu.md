# VT3xx SPU (sound CPU)

How to lay out code, data and audio pipelines on the VT369 sound coprocessor (`vt3xx_spu`).
Register definitions live in [spu.toml](../regs/spu.toml) ([spu_hw.inc](../src/inc/spu_hw.inc) and [vt_spu.inc](../src/inc/vt_spu.inc)).
For the stock on-die ADPCM/synth driver instead of custom code, see [spu-rom](spu-rom.md).

## Memory regions and isolation

Both CPUs have isolated buses bridged only by 2 KiB of shared RAM (`$4800–$4FFF` ↔ `$1800–$1FFF`).
The SPU sees neither main RAM, PPU, APU nor storage.
The main CPU sees neither SPU private RAM nor SPU MMIO (`$2100–$2832`).

- **Private RAM (`$0000–$17FF`, 6 KiB):** Zero page, stack (`$0100`) and SPU-private buffers.
- **Shared RAM (`$1800–$1FFF`, 2 KiB):** Uploaded SPU code, host mailbox and workspaces.
  Top bytes hold SPU vectors: IRQ (`$1FF8`), NMI (`$1FFA`) and RESET (`$1FFC`).
- **On-die ROM (`$4000–$47FF`, 2 KiB):** Stock driver (main CPU reads it at `$1000–$17FF`).
- **24-bit flash (`extdata`):** Read-only sample bus from `VT_BASE`, paged via `spu_setdbk` and `spu_ldabank_*`.

Hold reset (`VT_SPU_HOLD_RESET`), copy code to `$4800+`, set vectors at `$4FF8–$4FFD`, then write `VT_SPU_RUN`.
No SPU-to-main-CPU IRQ exists; both cores poll a shared-RAM mailbox.

## Toolchain and ISA extensions

Assemble SPU code with `ca65 --cpu 6502` and the macros in [spu_hw.inc](../src/inc/spu_hw.inc).
Never pass `--cpu 65C02`: VT3xx remaps `phx`/`phy`/`plx`/`ply` and uses `$5A`/`$7A` for the data bank.

Over 6502, the core adds `BRA`, stack X/Y ops, `vtadcx` and 24-bit flash reads.
It also runs faster than a 6502 (7 cycles vs. 8 in a test loop).

## Audio pipeline and timer IRQ

The 10.74 MHz sample timer is the only documented SPU IRQ source (R1).
Load a negative 16-bit period low byte first (`65536 − reload` clocks, R14).
Enable counting and IRQ, then ack inside the ISR before `RTI`.

All audio ports from `$2205` to `$2803` are big-endian; the low write triggers or latches.
A multi-channel driver (like [spu-rom](spu-rom.md)) runs three stages per timer IRQ:

1. **Decode:** Point `$2400:$2401` at an 8-byte RAM slot ([spu_hw.inc](../src/inc/spu_hw.inc)).
   `$2400` packs RAM page (`b4–0`), decoder select (`b7`: ADPCM/synth) and unknown `b6–5`.
   Poll busy and store samples little-endian.
2. **Mix:** Point the summer at those contiguous little-endian words (low write clears) and strobe per channel.
   The output register is writable, so double and clip in place.
3. **Output:** Write high byte then low byte to each 16-bit signed stereo R-2R DAC.

## Silicon vs emulator differences

Live [tester](../src/README.md) runs (2026-12-31) and the on-die ROM diverge from R1, R3 and R14:

- **Clock and maps:** R1 assumes 21.48 MHz; R3 lists 2 KiB RAM and 4 KiB ROM.
  R14 mirrors GPIO port B (`$4148–$414B`) at `$2114–$2117`.
- **Opcodes:** R1 and R14 treat `$80` (`BRA`) as a 2-byte `NOP`.
  R1 swaps `plx` and `ply`; the live ROM matches R14.
- **Audio blocks:** R1 and R14 sum four words per strobe and ignore decoder page `$98`/`$18`.
  ADPCM output is twice R14's level, and R14 ignores DAC 1.
