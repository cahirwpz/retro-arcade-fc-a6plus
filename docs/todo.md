# Open tasks and questions

Everything still to measure or verify on live hardware.
Only an A6Plus console is available, so list only questions that board can answer.
When verified, update the owning page (and `hwref/` if needed) and remove the item here.

Runnable verification probes live in [src](../src/README.md).

## CPU, banking and VRAM

- [ ] Check whether `VT_WIN_OAM` exists.
- [ ] Check whether `VT_ALU_DIV_LO` ever reads busy ([cpu](cpu.md#caveats)).
- [ ] Test `VT_WRAM` ROM-bank mapping for all four `VT_CPU_EXT2421`/`VT_PRG_XRWB` pairs ([banking](banking.md)).
- [ ] Test bulk OAM DMA and the `VT_DMA_LEN_*` lengths other than 32 and 256.
  Also test `VT_DMA_EXT` values `$00–$03` and whether [NTSC palette DMA](vram.md#ntsc-palette-dma) is off by one.
- [ ] Check whether legacy VT03 second-APU ports (`$4020–$4035`) output audio, also alongside DMA.
  The first try ([R27]) was silent, with the second DAC off.
  `tester` test 7 now enables it with `$4030` bit 3 (VT18, [R13]).
- [ ] Probe `VT_EXT_ROM_BANK`, and find why `VT_XIP_BUS_CPU2X` hangs the A6Plus.
- [ ] Probe CHR-RAM bits (`VT_BANK_CHRRAM`, `VT_MAPPER_CHRRAM`), `VT_PRG_IRQ_HSYNC` and the `VT_CPU_EXT2421` [IRQ](irq.md) delay.

## Video

- [ ] Check whether 64-sprite mode leaves enough time for [ROM sprites](boards/a6plus/hardware.md#flash-speed-limits) on the A6Plus.
- [ ] Test VT03 planar 4bpp tiles and sprites.
- [ ] Confirm `VT_VID2_EXT` gates `VT_WIN_CGRAM_SPR` aliasing on silicon, and identify `VT_VID2_BIT1`.
- [ ] Identify `VT_VID2_BIT4` ([video](video.md)).
- [ ] Test `VT_NT_FORMAT` bit 0, `VT_VID0_HIRES` and `VT_VID0_BIT6` ([backgrounds](backgrounds.md), [video](video.md)).

## SPU

- [ ] Test the SPU instructions in [spu_isa.toml](../hwref/spu_isa.toml) that are not yet `observed`.
- [ ] Map faster-than-6502 SPU instructions and test the `SPU_GPIO_B_*` Port B mirror ([R14]).
- [ ] Verify 2× ADPCM volume scaling ([spu-adpcm](spu-adpcm.md)) and live audio from the stock [SPU ROM](spu-rom.md).
- [ ] Verify the [R14] ADPCM step table and filter equations ([spu-adpcm](spu-adpcm.md)) on live hardware.
- [ ] Test each DAC alone, DAC byte order and main-CPU port `VT_SPU_2102`.
- [ ] Probe `SPU_ADPCM_ADDR_HI` bits 6–5, decode `SPU_DSP_BASE` and identify the synth slot format ([spu-rom](spu-rom.md#caveats)).

## Hardware probing

- [ ] Measure A6Plus [panel](boards/a6plus/panel.md) supply, backlight, FPC pinout, bus width/polarity and panel ID.
- [ ] Check whether `VT_SYS_41B3`/`41B4` set A6Plus volume, and read the [ADC](peripherals.md).
- [ ] Tap Port A bit 7 to determine [UART](uart.md) baud rate, divider formula and clock (`$7B`/`$05`).
- [ ] Confirm `W25Q64JV` JEDEC RDID (`EF 40 17`) and test external 24C16 TF-slot [recovery](recovery.md).

[R13]: ../hwref/sources.toml "VRT VT18 Data Sheet Rev A9"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R27]: ../hwref/sources.toml "A6Plus console runs"
