# References and provenance

This page records the sources for hardware and format claims.
Reference dumps and physical measurements describe different specimens.

## Evidence

- **Observed / measured**: a local reading, marking or checked file.
- **Strong inference**: several matching clues, without physical confirmation.
- **Candidate / reference**: outside documentation that still needs testing.
- **Unknown**: not yet measured or decoded.

## Sources

**R1.** [MAME A6Plus driver](https://github.com/mamedev/mame/blob/master/src/mame/nintendo/nes_vt369_vtunknown.cpp)
and [VT36x SoC implementation](https://github.com/mamedev/mame/blob/master/src/mame/nintendo/nes_vt369_vtunknown_soc.cpp).

Read 2026-12-29; moving branch. The driver records the ROM and disk hashes.

**R2.** Private reference card analysis, 2026-12-11.

The owner's
`a6plus-mapa-sd.csv` records filesystem paths, offsets and header shapes.
The catalogue itself is not shipped.

**R3.** [NESdev VTxx](https://nesdev.cornel.contact/wiki/VTxx/),
[VT03](https://www.nesdev.org/wiki/VT03),
[VT02+ PRG banking](https://www.nesdev.org/wiki/VT02%2B_PRG-ROM_Bankswitching)
and [mapper 256](https://www.nesdev.org/wiki/NES_2.0_Mapper_256).
Read 2026-12-31; reference for VT registers and maps, not a chip ID.

**R4.** [Sitronix ST7789V, version 1.0](https://dl.espressif.com/dl/schematics/ST7789V_SPEC_V1.0.pdf).
Command tables and 8080 bus modes.

**R5.** [A6 Plus retail listing](https://www.keepretro.com/products/powkiddy-a6-plus).
Retail dimensions and features may vary across revisions.

**R6.** [Ronbo RB032D24N18B](https://www.ronboe.com/shop/rb032d24n18b/).
Candidate panel, read 2026-12-29.

**R7.** [EYA E32018S](https://www.eya-display.com/e32018s/).
Candidate panel, read 2026-12-29.

**R8.** [PocketPlug A6Plus notes](https://www.rettercorp.com/exploit/hcode91-pocketplug).
Independent description of menu flash loading; not measured here.

**R9.** [MAME chdman manual](https://docs.mamedev.org/tools/chdman.html).
Raw image conversion.

**R10.** [NESdev MMC3](https://www.nesdev.org/wiki/MMC3).
Standard mapper behavior, not a VT369 guarantee.

**R11.** [BL-903-16B](https://github.com/cahirwpz/BL-903-16B)
and [demoscene-nes](https://github.com/cahirwpz/demoscene-nes).
Repository conventions and MIT checks reused from BL-903-16B.

**R12.** [SD Physical Layer Simplified Specification](https://www.sdcard.org/downloads/pls/).
SD Association; SD 2.0+ SD-mode and SPI-mode command reference.
