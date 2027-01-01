# VT3xx SPU (sound CPU)

How to communicate with, boot and program the VT369 sound coprocessor (`vt3xx_spu`).
Register and instruction definitions live in [spu.toml](../hwref/regs/spu.toml) and [spu_isa.toml](../hwref/spu_isa.toml).
For the stock on-die driver instead of custom code, see [spu-rom](spu-rom.md).

## Memory regions and isolation

Both CPUs have separate buses bridged only by 2 KiB of shared RAM (`VT_SPU_RAM` ↔ `SPU_SHARED_RAM`).
The SPU sees neither main RAM, PPU, APU nor storage.
The main CPU sees neither `SPU_PRIV_RAM` nor `SPU_REGS` ([memory-map](memory-map.md#spu)).

```mermaid
flowchart LR
  CPU["Main CPU"] <-->|"VT_SPU_RAM\n(2 KiB mailbox + vectors)"| SPU["SPU core\n6 KiB SPU_PRIV_RAM\n2 KiB SPU_ROM"]
  FLASH["24-bit flash (extdata)\nfrom VT_BASE"] --> SPU
  SPU -->|"10.74 MHz Timer IRQ"| DEC["1. ADPCM Decode"]
  DEC --> MIX["2. 16-bit Summer"]
  MIX --> DAC["3. Stereo R-2R DACs"]
```

- **Private RAM (`SPU_PRIV_RAM`, 6 KiB):** Zero page, stack (`$0100`) and SPU-only buffers.
- **Shared RAM (`SPU_SHARED_RAM`, 2 KiB):** Mailbox, small SPU code and `VT_SPU_VEC_*` vectors at top.
- **On-die ROM (`SPU_ROM`, 2 KiB):** Stock driver, mirrored to main CPU at `VT_SPU_ROM_IMAGE`.
- **24-bit flash (`extdata`):** Read-only bus from `VT_BASE`, paged via `spu_setdbk`/`spu_ldabank_*`.

## CPU-to-SPU interface

Hardware defines no fixed IPC protocol, FIFO or cross-CPU interrupt.
The bridge is `VT_SPU_CTRL`, `VT_SPU_RAM` and the six vector bytes (`VT_SPU_VEC_*`).
Both cores synchronize by polling shared RAM.

- **Stock ROM:** Hold `VT_SPU_HOLD_RESET`, point `VT_SPU_VEC_*` at `VT_SPU_ROM_*` entries and write `VT_SPU_RUN` ([spu-rom](spu-rom.md)).
- **Custom code:** Hold reset, upload to `VT_SPU_RAM`, set `VT_SPU_VEC_*` and write `VT_SPU_RUN`.
  Larger drivers use a shared-RAM loader copying flash into `SPU_PRIV_RAM` (`dump`, `denv150` [R22]).
- **Sample feeding:** Drivers stream ADPCM from 24-bit flash (`extdata`) or CPU-fed shared-RAM ring buffers.
  Ring buffers dominate VT369 dumps (`240in1ar` [R19], `36pcase` [R20]).

## Toolchain and ISA extensions

Assemble SPU code as plain 6502 (`ca65 --cpu 6502`) with [spu_isa.toml](../hwref/spu_isa.toml) macros.
Never pass `--cpu 65C02`: VT3xx remaps `phx`/`phy`/`plx`/`ply` and assigns `$5A`/`$7A` to the data bank.

Extensions add `spu_bra`, stack X/Y ops, `spu_adcx` and 24-bit flash reads.
Loops run slightly faster than on 6502 (7 cycles vs. 8).

## Audio pipeline and timer IRQ

The 10.74 MHz sample timer is the only documented SPU IRQ source (MAME [R1]).
Load `65536 − N` low byte first (NintendulatorNRS [R14]): `$FAC2` = 8 kHz, `$FD61` = 16 kHz.
Enable counting and IRQ in `SPU_TMR_CTRL`, and write `SPU_TMR_ACK` before `RTI`.

All 16-bit audio ports are big-endian; the low-byte write triggers or latches.

1. **Decode:** Point `SPU_ADPCM_ADDR_HI`/`LO` at an 8-byte slot (`SPU_ADPCM_DEC_EN`); poll `SPU_ADPCM_STAT`.
2. **Mix:** Point `SPU_ADD_ADDR_HI`/`LO` at little-endian samples, strobe per channel, then double/clip `SPU_ADD_RES_*`.
3. **Output:** Write high then low byte to `SPU_DAC0_*` and `SPU_DAC1_*`.

## Caveats

Console runs ([R30], [R31]) and ROM ([R17]) diverge from MAME ([R1]), NESdev ([R3]) and NintendulatorNRS ([R14]):

- **Startup port:** Four dumps ([R19]–[R22]) write `$04` to `VT_SPU_2102` before SPU upload (`unconfirmed`).
  Console runs booted without writing it.
- **Clock and maps:** [R1] assumes 21.48 MHz; [R3] lists 2 KiB RAM and 4 KiB ROM.
  [R14] mirrors `VT_GPIO_B_*` at `SPU_GPIO_B_*`.
- **Opcodes:** [R1] and [R14] treat `$80` (`spu_bra`) as a 2-byte `NOP`; [R1] swaps `plx`/`ply`.
- **Audio blocks:** [R1] and [R14] sum four words per strobe and ignore `SPU_ADPCM_DEC_EN`.
  Silicon ADPCM level is twice [R14]'s, and [R14] ignores `SPU_DAC1_*`.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R22]: ../hwref/sources.toml "denv150 reference flash dump"
[R30]: ../hwref/sources.toml "A6Plus console run: SPU boot and RAM"
[R31]: ../hwref/sources.toml "A6Plus console run: SPU timer, summer, ADPCM"
