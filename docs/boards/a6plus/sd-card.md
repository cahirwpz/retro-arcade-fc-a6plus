# TF card and SDHC DMA

How to boot `/GAMES` ROMs, use SDHC read/write DMA safely and work with stock cards.
No card image or extracted game content belongs in Git.
Register definitions live in [vt_sd.toml](../../../regs/vt_sd.toml) and [vt_spi.toml](../../../regs/vt_spi.toml) ([vt_sd.inc](../../../src/inc/vt_sd.inc), [vt_spi.inc](../../../src/inc/vt_spi.inc)).

## Running homebrew

Format a spare TF card as FAT16/32 without `/SYS/POTS.DLL`, and put `.NES` files in `/GAMES`.
The cold-boot loader (`bank_3e`) opens a built-in `/GAMES` browser with long-filename (LFN) support.
SD 2.0+ commands detect cards (R12) with no detect pin; hot-insert requires a reset.

- **Header rules:** The loader accepts only `(flags6 & 0xF0)` equal to `0x00` (NROM) or `0x40` (MMC3).
  It overwrites bytes `0–3` with `NES\x1A` and ignores bytes `7–15`, so NES 2.0 ROMs boot too.
- **Size cap:** Non-system ROMs cannot exceed **1 MiB** (16 × 64 KiB NOR staging blocks).
- **Flash cache:** Selected ROMs stage into NOR `0x100000–0x1FFFFF` and cache by path and name ([boot](boot.md#staging-and-gametabl-cache)).
  Change filenames per build (`make card` / [mkcard.py](../../../tools/README.md#card-image-builder) hashes them automatically).
- **Hazards:** The stock driver never writes to the card, but `/GAMES/SDSYSTEM.BIN` wipes NOR from `0x000000` ([hazards](boot.md#firmware-updater-hazards)).

## SDHC sector DMA from homebrew

Live hardware verified raw 512-byte SDHC read (`$4340–$4347`) and write (`$4330–$4337`) DMA (`src/roms/dumper/`).
The stock loader leaves the card initialized, or your ROM can re-initialize it over `$4310–$4328`.

1. Enable `VT_CPU_FULL` (`$A1`), MMC3 WRAM (`$A001`) and `VT_MUX_DMA_EN` (`$415E` bit 2).
2. Point DMA at WRAM (`$7A00`) and write the 32-bit LBA (byte 3 starts transfer).
3. Poll `VT_SD_DMA_STAT` (`$431C`) bit 0 and write `$01` to acknowledge.

**Blank the PPU (`PPUMASK=$00`) during SD write DMA.**
Active scanline fetches contend with the RAM bus, glitching the display and duplicating 4-byte DMA words.
Pre-allocate contiguous sentinel-tagged files (like `make card --dumper-slots`) when writing without a FAT driver.

## Stock card layout and ROM injection

With `/SYS/POTS.DLL` present, `bank_3e` sets `HANDOFF_MODE=$A5` for `bank_7f`'s stock SD list (XOR-decoded paths at `0x0E8000`).
Convert a legally obtained CHD with `chdman extractraw` (R9); hardware testing verified both stock and `/GAMES` boot.

**Table 1.** Reference MAME disk identity (R1) and example slot (R2)

| Field | Reference card (`a6plus.chd`) | Example slot (`/BACK/CLTNE.JBQ`) |
| --- | --- | --- |
| Identity / offset | 512 MB; SHA-1 `ce8fb23443008c921c6541e71da37c1dc6a06e5f` | Offset `0x00143000`, contiguous |
| Payload / header | FAT with hidden NES payloads (R2) | 65,552 B; iNES mapper 4, 32+32 KiB, H-mirror |

To inject into a stock image copy, preserve entry, allocation and header via [vt369 inject](../../../tools/README.md#rom-injection).
Back up your flash first; see [recovery](../../recovery.md) for de-bricking.
