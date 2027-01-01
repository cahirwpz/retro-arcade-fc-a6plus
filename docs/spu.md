# VT3xx SPU (sound CPU)

How to lay out code, data and audio on the VT369 sound coprocessor (`vt3xx_spu`).
Register and instruction definitions live in [spu.toml](../hwref/regs/spu.toml) and [spu_isa.toml](../hwref/spu_isa.toml).
To use the stock on-die ADPCM/synth driver instead of custom code, see [spu-rom](spu-rom.md).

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
- **Shared RAM (`SPU_SHARED_RAM`, 2 KiB):** Uploaded SPU code, mailbox and vectors (`VT_SPU_VEC_*`) at top.
- **On-die ROM (`SPU_ROM`, 2 KiB):** Stock driver, mirrored to the main CPU at `VT_SPU_ROM_IMAGE`.
- **24-bit flash (`extdata`):** Read-only bus from `VT_BASE`, paged via `spu_setdbk` and `spu_ldabank_*`.

Hold reset (`VT_SPU_HOLD_RESET`), copy code to `VT_SPU_RAM`, set `VT_SPU_VEC_*` and write `VT_SPU_RUN`.
No SPU-to-main-CPU IRQ exists; both cores synchronize by polling shared RAM.

## Toolchain and ISA extensions

Assemble SPU code as plain 6502 (`ca65 --cpu 6502`) using the extension macros from [spu_isa.toml](../hwref/spu_isa.toml).
Never pass `--cpu 65C02`: VT3xx remaps `phx`/`phy`/`plx`/`ply` and assigns `$5A`/`$7A` to the data bank.

Over 6502, the core adds `spu_bra`, stack X/Y ops, `spu_adcx` and 24-bit flash reads.
It also executes slightly faster than a 6502 (7 cycles vs. 8 in a tight loop).

## Audio pipeline and timer IRQ

The 10.74 MHz sample timer is the only documented SPU IRQ source (MAME [R1]).
Load a negative 16-bit period low byte first (`65536 − reload` clocks, NintendulatorNRS [R14]).
`$FAC2` gives 8 kHz and `$FD61` gives 16 kHz.

Enable counting and IRQ in `SPU_TMR_CTRL`, and write `SPU_TMR_ACK` before `RTI`.

All 16-bit summer, decoder and DAC ports are big-endian; the low-byte write triggers or latches.
Per timer IRQ, a multi-channel driver runs three stages:

1. **Decode:** Point `SPU_ADPCM_ADDR_HI`/`LO` at an 8-byte RAM slot.
   The high byte packs RAM page, `SPU_ADPCM_DEC_EN` and two unknown bits; poll `SPU_ADPCM_STAT`.
2. **Mix:** Point `SPU_ADD_ADDR_HI`/`LO` at contiguous little-endian samples (low write clears) and strobe per channel.
   Double and clip `SPU_ADD_RES_HI`/`LO` in place.
3. **Output:** Write high byte then low byte to each signed 16-bit stereo DAC (`SPU_DAC0_*`, `SPU_DAC1_*`).

## Caveats

Console runs ([R30], [R31]) and ROM ([R17]) diverge from MAME ([R1]), NESdev ([R3]) and NintendulatorNRS ([R14]):

- **Clock and maps:** [R1] assumes 21.48 MHz; [R3] lists 2 KiB RAM and 4 KiB ROM.
  [R14] mirrors GPIO Port B (`VT_GPIO_B_*`) at `SPU_GPIO_B_*`.
- **Opcodes:** [R1] and [R14] treat `$80` (`spu_bra`) as a 2-byte `NOP`; [R1] swaps `plx`/`ply`.
- **Audio blocks:** [R1] and [R14] sum four words per strobe and ignore `SPU_ADPCM_DEC_EN` (`$98` vs. `$18`).
  Silicon ADPCM level is twice [R14]'s, and [R14] ignores `SPU_DAC1_*`.

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R3]: ../hwref/sources.toml "NESdev VTxx / VT02+ / VT03 docs"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R30]: ../hwref/sources.toml "A6Plus console run: SPU boot and RAM"
[R31]: ../hwref/sources.toml "A6Plus console run: SPU timer, summer, ADPCM"
