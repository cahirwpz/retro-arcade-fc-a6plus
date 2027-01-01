# Open tasks and questions

Everything still to measure or verify on live hardware.
Only an A6Plus console is available, so list only questions that board can answer.
When verified, update the owning page (and `hwref/` if needed) and remove the item here.

Runnable verification probes live in [src](../src/README.md).

## CPU, banking and VRAM

- [ ] Verify direct windows (`VT_WIN_NTRAM`, `VT_WIN_CGRAM`), `VT_REGION_STAT`, [mul/div](cpu.md) and [bulk VRAM DMA](vram.md) on silicon.
- [ ] Check whether `VT_WIN_CGRAM` reads back or is write-only (NintendulatorNRS [R14]), and whether `VT_WIN_OAM` exists.
- [ ] Test `VT_WRAM` ROM-bank mapping for all four `VT_CPU_EXT2421`/`VT_PRG_XRWB` pairs ([banking](banking.md)).
- [ ] Test `VT_DMA_EXT` values `$00–$03` and whether [NTSC palette DMA](vram.md#ntsc-palette-dma) is off by one.
- [ ] Check whether legacy VT03 second-APU ports (`$4020–$4035`) output audio alongside DMA.
- [ ] Probe `VT_XIP_BUS_CPU2X`, `VT_XIP_BUS_BIT1` and `VT_EXT_ROM_BANK`.
- [ ] Probe CHR-RAM bits (`VT_BANK_CHRRAM`, `VT_MAPPER_CHRRAM`), `VT_PRG_IRQ_HSYNC` and the `VT_CPU_EXT2421` [IRQ](irq.md) delay.

## Video

- [ ] Verify RGB555 palettes, packed 4bpp/8bpp tiles, VT03 4bpp sprites and `VT_SPR_HIGH` vs. `VT_SPR_DMA_HI` 128-sprite DMA.
- [ ] Test `16×16` 8bpp sprites (`VT_EXT_VID1 = $0F`) seen in `rtvgc300` ([R21]); [R14] caps 8bpp at `8×16`.
- [ ] Check whether the split `VT_PPU_COLCOMP` palette is RGB555 ([R14]) or VT03 12-bit (MAME [R1]).
- [ ] Confirm `VT_VID2_EXT` gates `VT_WIN_CGRAM_SPR` aliasing on silicon, and identify `VT_VID2_BIT1`.
- [ ] Check whether `VT_VID2_BIT4` mutes the APU on silicon.
- [ ] Test `VT_NT_FORMAT` bit 0, `VT_VID0_HIRES` and `VT_VID0_BIT6` ([backgrounds](backgrounds.md), [video](video.md)).

## SPU

- [ ] Check SPU flash 64 KiB bank-end wrap ([R14]) vs. carry ([R1]), and test `spu_ldabank_aby` ([spu-core](spu-core.md)).
- [ ] Record a live SPU opcode verification run so [spu_isa.toml](../hwref/spu_isa.toml) cites `observed` evidence.
- [ ] Map faster-than-6502 SPU instructions and test the `SPU_GPIO_B_*` Port B mirror ([R14]).
- [ ] Verify 2× ADPCM volume scaling ([spu-adpcm](spu-adpcm.md)) and live DAC audio from the stock [SPU ROM](spu-rom.md).
- [ ] Verify the [R14] ADPCM step table and filter equations ([spu-adpcm](spu-adpcm.md)) on live hardware.
- [ ] Test DAC byte order and main-CPU port `VT_SPU_2102`.
- [ ] Probe `SPU_ADPCM_ADDR_HI` bits 6–5, decode `SPU_DSP_BASE` and identify the synth slot format ([spu-rom](spu-rom.md#caveats)).

## Hardware probing

- [ ] Match printed A6Plus buttons to `JOY1` pad bits (owner reports a mismatch).
- [ ] Measure A6Plus [panel](boards/a6plus/panel.md) supply, backlight, FPC pinout, bus width/polarity and panel ID.
- [ ] Check whether `VT_SYS_41B3`/`41B4` set A6Plus volume, and read the [ADC](peripherals.md).
- [ ] Tap Port A bit 7 to determine [UART](uart.md) baud rate, divider formula and clock (`$7B`/`$05`).
- [ ] Confirm `W25Q64JV` JEDEC RDID (`EF 40 17`) and test external 24C16 TF-slot [recovery](recovery.md).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
