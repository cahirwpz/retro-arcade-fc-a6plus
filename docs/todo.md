# Open tasks and questions

Open checks that a live A6Plus can answer.
When verified, update the owning page (and `hwref/` if needed) and remove the item.

Runnable probes live in [src](../src/README.md); tester 8 means test 8.

## CPU, banking and VRAM

### CPU and memory

- [ ] Check whether [CHR-RAM](banking.md#chr-banking-and-shared-prgchr) shares `VT_WRAM` or SPU RAM and exceeds 8 KiB.
- [ ] Draw 2bpp and 4bpp tiles from CHR-RAM.
- [ ] Set `VT_MAPPER_CHRRAM` from RAM; from flash it hangs.

### Banking, IRQ and DMA

- [ ] Find which handler writes re-arm the [scanline IRQ](irq.md) for `N + 1` lines.
- [ ] Test [DMA](vram.md#caveats) from PRG ROM with `VT_DMA_EXT` bit 0 set.
- [ ] Test `VT_WIN_OAM`, bulk OAM DMA and the [NTSC palette](vram.md#ntsc-palette-dma) shift with pictures.
  Neither target reads back.

## Video

### Sprites

- [ ] Test whether slow SPI flash causes [ROM sprite loss](boards/a6plus/hardware.md#flash-speed-limits).
  Vary size, depth, mode and sprites per line; compare with NTRAM tiles.
- [ ] Test NTRAM sprites with 128-sprite OAM, large sizes, flips, `VT_VID1_SPR_NEG` and visible BG.
- [ ] Compare BG priority with the [NES rules]; VT369 may differ (`unconfirmed`).
  Overlap an earlier behind-BG sprite with a later front sprite.
- [ ] Test sprite 0 hit and overflow.
- [ ] Make tester 6 accept known ROM sprite loss.

### Modes and backgrounds

- [ ] Test VT03 planar 4bpp tiles and sprites.
- [ ] Confirm `VT_VID2_EXT` gates `VT_WIN_CGRAM_SPR` aliasing.
- [ ] Identify `VT_VID2_BIT1` and `VT_VID2_BIT4` ([video](video.md)).
- [ ] Test 10-bit [nametables](backgrounds.md) with nonzero tile bits 9–8, and 16-bit ones (`VT_NT_FORMAT` bit 0).
- [ ] Test `VT_VID0_HIRES` and `VT_VID0_BIT6`.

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

[NES rules]: https://www.nesdev.org/wiki/PPU_sprite_priority "NESdev Wiki: PPU sprite priority"
[R14]: ../hwref/sources.toml "NintendulatorNRS"
