# Open tasks and questions

Everything still to measure or verify on live hardware.
The only console available is an A6Plus, so list only what it can answer.
When finished, update the owning page and delete the item here.

## CPU, banking and VRAM

- [ ] Run [tester](../src/README.md) tests 1–4: `VT_WIN_NTRAM`/`VT_WIN_CGRAM` mirrors, `VT_REGION_STAT`, [mul/div](cpu.md) and [bulk DMA](vram.md).
- [ ] Check whether `VT_WIN_CGRAM` reads back or is write-only (R14), and whether `VT_WIN_OAM` exists.
- [ ] Rerun test 2 for each `VT_CPU_EXT2421` and `VT_PRG_XRWB` pair; [games](banking.md) use 0 and 1.
- [ ] Test `VT_DMA_EXT` values `$00–$03`, and whether [NTSC palette DMA](vram.md#ntsc-palette-dma) is off by one.
- [ ] Check whether VT03 2nd APU (`$4020–$4035`) outputs audio alongside DMA.
- [ ] Probe `VT_XIP_BUS_CPU2X`, `VT_XIP_BUS_BIT1` and `VT_EXT_ROM_BANK`.
- [ ] Probe [banking](banking.md) CHR-RAM bits (`VT_BANK_CHRRAM`, `VT_MAPPER_CHRRAM`), `VT_PRG_IRQ_HSYNC` and the `VT_CPU_EXT2421` IRQ delay.

## Video

- [ ] Run [tester](../src/README.md) tests 5–6: RGB555, packed 4bpp/8bpp, `VT_SPR_HIGH` vs. `VT_SPR_DMA_HI` 128-sprite DMA and VT03 4bpp sprites.
- [ ] Test `16×16` 8bpp sprites (`VT_EXT_VID1` = `$0F`) as in R21; R14 caps 8bpp at `8×16`.
- [ ] Check whether the split `VT_PPU_COLCOMP` palette is RGB555 (R14) or VT03 12-bit (R1).
- [ ] Confirm `VT_VID2_EXT` gates `VT_WIN_CGRAM_SPR` aliasing on silicon, and identify `VT_VID2_BIT1`.
- [ ] Check whether `VT_VID2_BIT4` mutes the APU (test 7).
- [ ] Test `VT_NT_FORMAT` bit 0, `VT_VID0_HIRES` and `VT_VID0_BIT6`, as listed in [video-modes](video-modes.md).

## SPU

- [ ] Check SPU flash bank-end wrap (R14) vs. carry (R1), and test `spu_ldabank_aby`.
- [ ] Record the opcode line of test 8, so [spu_isa.toml](../hwref/spu_isa.toml) can cite a console run.
- [ ] Map faster-than-6502 SPU instructions and test the `SPU_GPIO_B_*` Port B mirror (R14).
- [ ] Verify 2× ADPCM volume scaling (test 9) and run the stock [SPU ROM](spu-rom.md) on hardware.
- [ ] Write down the ADPCM predictor equations (R14) and check them on the console.
  [spu-rom](spu-rom.md#adpcm-sample-format) wrongly says that `spu_hw.inc` holds them.
- [ ] Test DAC byte order and main-CPU port `VT_SPU_2102`.
- [ ] Probe `SPU_ADPCM_ADDR_HI` bits 6–5, decode the `SPU_DSP_BASE` block and identify the synth slot format ([spu-rom](spu-rom.md#unclear-behavior)).

## Hardware probing

- [ ] Match printed A6Plus buttons to `JOY1` pad bits (`tester` test 10; owner reports mismatch).
- [ ] Measure A6Plus [panel](boards/a6plus/panel.md) supply, backlight, FPC pinout, bus width/polarity and read panel ID.
- [ ] Check whether `VT_SYS_41B3`/`41B4` set the A6Plus volume, and read the [ADC](peripherals.md).
- [ ] Tap Port A bit 7 to confirm [UART](uart.md) `115200 8N1` baud rate and crystal (`$057B`).
- [ ] Confirm `W25Q64JV` JEDEC RDID (`EF 40 17`) and test external 24C16 TF-slot [recovery](recovery.md).
