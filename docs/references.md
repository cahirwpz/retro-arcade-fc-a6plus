# References and provenance

This page records the sources for hardware and format claims.
Baseline 6502 and NES architecture come from the [NESdev Wiki](https://www.nesdev.org/wiki/Nesdev_Wiki).
Reference dumps and physical measurements describe different specimens.

## Evidence

Every register, bit, memory region and SPU instruction in `hwref/` carries one of these labels.
Its `proof` lists source numbers, such as `["R16", "R19"]`.
[consoles.json](consoles.json) labels each console the same way, without `proof`.

**Table 1.** Evidence levels, strongest first

| Label | Meaning | Proof it needs |
| --- | --- | --- |
| `observed` | Seen on the owner's console | A console run |
| `dump` | Shown by code or data, never run here | A [reference dump](dumps.md) |
| `nes` | Standard NES behavior, assumed to carry over | None |
| `emulator` | Modeled by an emulator only | An emulator from [Sources](#sources) |
| `unconfirmed` | A guess or an old datasheet | None |

- The stronger label wins a conflict, and a mixed entry takes its weakest label.
- A bit takes its register's label unless it carries a weaker one.
- A label may rise when its proof exists.
- It may fall only with a new `downgrade` reason, because a label can be wrong.

`checks/evidence.py` enforces this against the last commit, or `--base REV`.
Elsewhere, **strong inference** means several matching clues without confirmation.

## Sources

The list comes from [sources.toml](../hwref/sources.toml); edit that and run `make hwref`.
It also lists the [reference dumps](dumps.md) and the runs on the owner's console.
Console findings describe the VT369 unless a board page says otherwise.

<!-- begin generated from hwref/sources.toml: documents -->

**R1.** [MAME VT369 driver](https://github.com/mamedev/mame/blob/master/src/mame/nintendo/nes_vt369_vtunknown.cpp)
and [VT36x SoC implementation](https://github.com/mamedev/mame/blob/master/src/mame/nintendo/nes_vt369_vtunknown_soc.cpp), read 2026-12-29.
Moving branch; the driver records the ROM and disk hashes.

**R2.** Private reference card analysis, 2026-12-11.
The unshipped `a6plus-mapa-sd.csv` records filesystem paths, offsets and header shapes.

**R3.** [NESdev VTxx](https://nesdev.cornel.contact/wiki/VTxx/),
[VT02+ Registers](https://nesdev.cornel.contact/wiki/VT02+_Registers/),
[VT03](https://www.nesdev.org/wiki/VT03),
[VT02+ PRG banking](https://www.nesdev.org/wiki/VT02%2B_PRG-ROM_Bankswitching)
and [mapper 256](https://www.nesdev.org/wiki/NES_2.0_Mapper_256), read 2026-12-31.
Reference for VT registers and maps, not a chip ID.

**R4.** [Sitronix ST7789V, version 1.0](https://dl.espressif.com/dl/schematics/ST7789V_SPEC_V1.0.pdf).
Command tables and 8080 bus modes.

**R5.** [A6 Plus retail listing](https://www.keepretro.com/products/powkiddy-a6-plus).
Retail dimensions and features may vary across revisions.

**R6.** [Ronbo RB032D24N18B](https://www.ronboe.com/shop/rb032d24n18b/), read 2026-12-29.
Candidate panel.

**R7.** [EYA E32018S](https://www.eya-display.com/e32018s/), read 2026-12-29.
Candidate panel.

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

**R13.** [VRT VT18 Data Sheet Rev A9](http://www.vrt.com.tw/old_site/admin/upload/datasheet/VT18%20Data%20Sheet%20RevisionA9%20_ENG.pdf)
(2008-10-14) and [VRT datasheets](http://www.vrt.com.tw/datasheet.htm).
Official VT18 predecessor docs; VRT published no VT368/VT369 datasheet.

**R14.** [NintendulatorNRS 2026-11-06](https://symphoniae.com/nrs/NintendulatorNRS/NintendulatorNRS-202611061000.7z), read 2026-12-31.
The archive ships its source in `src.7z`.

`OneBus_VT369.cpp` and `h_OneBus.cpp` model VT369 video, DMA, ALU and SPU.
An independent second opinion to R1, not a hardware guarantee.

**R15.** [cc65 source history](https://github.com/cc65/cc65), read 2026-12-31.
Commit `568b49d4` and older revisions.

Its history dates the loader's [C runtime](boards/a6plus/firmware.md#loader-toolchain).

<!-- end generated from hwref/sources.toml: documents -->
