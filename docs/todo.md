# Open tasks and questions

Open checks that a live A6Plus can answer.
When verified, update the owning page (and `hwref/` if needed) and remove the item.

Runnable probes live in [src](../src/README.md); tester 8 means test 8.

## CPU, banking and VRAM

### CPU and memory

- [ ] Set `VT_MAPPER_CHRRAM` from RAM; from flash it hangs.

### Banking, IRQ and DMA

- [ ] Test `VT_WIN_OAM`, bulk OAM DMA and the [NTSC palette](vram.md#ntsc-palette-dma) shift with pictures.
  Neither target reads back.

## Video

### Sprites

- [ ] Test sprite 0 hit and overflow.

### Modes and backgrounds

- [ ] Confirm `VT_VID2_EXT` gates `VT_WIN_CGRAM_SPR` aliasing.

## SPU and APU

### SPU core

- [ ] Test [SPU instructions](../hwref/spu_isa.toml) not yet `observed`, then scan other opcodes for additions and timing.
- [ ] Measure `spu_ldabank_*` speed and its effect on CPU and PPU flash reads.
- [ ] Test timer reload, late `SPU_TMR_ACK`, `VT_SPU_CTRL` bits and `SPU_PRIV_RAM` after reset.
- [ ] Scan `SPU_REGS` for unlisted ports, and test the `SPU_GPIO_B_*` mirror ([R14]).
- [ ] Make tester 8 and 9 show verdicts.

### Audio

- [ ] Test whether the summer saturates, and decode `SPU_ADD_CFG0`/`CFG1`.
- [ ] Verify the [R14] [ADPCM](spu-adpcm.md) step table, filters, 2× volume and decode time.
- [ ] Probe `SPU_ADPCM_ADDR_HI` bits 6–5, `SPU_DSP_BASE` and the synth slot format ([spu-rom](spu-rom.md#caveats)).
- [ ] Verify live audio from the stock [SPU ROM](spu-rom.md).
- [ ] Test each DAC alone, DAC byte order and `VT_SPU_2102`.
- [ ] Test the other APU channels, and DPCM in extended video.
- [ ] Check whether `VT_CPU_FULL` changes APU pitch or frame timing.

## Hardware probing

- [ ] Measure [panel](boards/a6plus/panel.md) supply, backlight, FPC pinout, bus width/polarity and panel ID.
- [ ] Check whether `VT_SYS_41B3`/`41B4` set volume, and read the [ADC](peripherals.md).
- [ ] Tap Port A bit 7 to determine [UART](uart.md) baud rate, divider formula and clock (`$7B`/`$05`).
- [ ] Confirm `W25Q64JV` JEDEC RDID (`EF 40 17`) and test external 24C16 TF-slot [recovery](recovery.md).

[R14]: ../hwref/sources.toml "NintendulatorNRS"
