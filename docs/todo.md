# Open tasks and questions

Everything still to measure or verify on live hardware.
When finished, update the owning page and delete the item here.

## CPU, banking and VRAM

- [ ] Run [tester](../src/README.md) tests 1–4: `$3000`/`$5000` mirrors, `$4119`, [mul/div](cpu.md) (`$4130–$4137`) and [bulk DMA](vram.md) (`$4024/$4034`).
- [ ] Check whether `$5000–$53FF` reads back or is write-only (R14), and whether `$5800–$59FF` direct OAM exists.
- [ ] Identify `VT_DMA_EXT` (`$412D`) bit roles and whether VT03 2nd APU (`$4020–$4035`) outputs audio alongside DMA.
- [ ] Probe `$411F` bits 0–1 (CPU 2× clock, XIP handoff bit) and `VT_EXT_ROM_BANK` (`$411E`).
- [ ] Probe [banking](banking.md) CHR-RAM bits (`$4105` b5, `$411D` b2) and HSYNC IRQ (`$410B` b7, `$411C` b5 delay).

## Video

- [ ] Run [tester](../src/README.md) tests 5–6: RGB555, packed 4bpp/8bpp, `$2008` vs. `$4201` 128-sprite DMA and VT03 4bpp sprites.
- [ ] Test `$201C=$22` + `$201D=$0F` for `16×16` 8bpp sprites (`rtvgc300` uses it; R14 caps 8bpp at `8×16`).
- [ ] Check whether the `$2010=$80` split palette is RGB555 (R14) or VT03 12-bit (R1).
- [ ] Confirm `$201E` bit 3 gates `$5200` aliasing on silicon, and identify `$201E` bit 1.
- [ ] Check whether `$201E` bit 4 mutes the APU (test 7); the launcher sets it.
- [ ] Test `$2050` bit 0 (16-bit nametables) and `$201C` bit 2 (high-resolution [video](video.md)).

## SPU

- [ ] Check SPU flash bank-end wrap (R14) vs. carry (R1), and test `$B7` (`spu_ldabank_aby`).
- [ ] Map faster-than-6502 SPU instructions and test the `$2114–$2117` Port B mirror (R14).
- [ ] Verify 2× ADPCM volume scaling (test 9) and run the stock [SPU ROM](spu-rom.md) on hardware.
- [ ] Probe `$2400` bits 6–5, decode `$2810–$2832` DSP and identify the bit-7=0 synth slot format ([spu-rom](spu-rom.md#unclear-behavior)).

## Hardware probing

- [ ] Match printed A6Plus buttons to `$4016` pad bits (`tester` test 10; owner reports mismatch).
- [ ] Measure A6Plus [panel](boards/a6plus/panel.md) supply, backlight, FPC pinout, bus width/polarity and read panel ID.
- [ ] Tap Port A bit 7 to confirm [UART](uart.md) `115200 8N1` baud rate and crystal (`$057B`).
- [ ] Confirm `W25Q64JV` JEDEC RDID (`EF 40 17`) and test external 24C16 TF-slot [recovery](recovery.md).
