# TF card

This page covers the reference card layout and the stock loader.
No card image or extracted game content belongs in Git.

## Reference image

**Table 1.** MAME disk identity (R1)

| Field | Value |
| --- | --- |
| Name | `a6plus.chd` |
| Media | 512 MB card, per driver comment |
| CHD SHA-1 | `ce8fb23443008c921c6541e71da37c1dc6a06e5f` |

Use a legally obtained image or your own card backup. MAME does not
supply the contents. Convert a CHD with `chdman extractraw` (R9).

Our earlier reference analysis found a FAT filesystem. Its short paths
and file extensions hide NES payloads (R2).
Some files use iNES headers; others replace parts of those headers.

**Table 2.** Example reference region (R2)

| Field | Value |
| --- | --- |
| File path | `/BACK/CLTNE.JBQ` |
| Byte offset | `0x00143000` |
| File size | 65,552 bytes |
| Header | Standard iNES, mapper 4, horizontal mirroring |
| PRG / CHR ROM | 32 KiB / 32 KiB |
| Allocation | Contiguous in reference analysis |

## Loader rules (reference dump)

Reference disassembly decoded how `bank_3e` and `bank_7f` handle cards.
Card detection uses SD 2.0+ commands (`$4310–$4328`, R12), without a detect pin.
Hot-inserting a card after reaching the menu has no effect until reset.

- **Stock card (`/SYS/POTS.DLL` present):** Sets `HANDOFF_MODE=$A5` for `bank_7f`.
  The stock menu enables its SD list and XOR-decodes paths (`0x0E8000`).
- **Custom card (`/SYS/POTS.DLL` absent):** Stays in `bank_3e` and opens `/GAMES`.
  Its built-in file browser supports FAT16/32 and long filenames (LFN).
- **Header bug and mapper filter:** The loader overwrites bytes `0–3` with
  `NES\x1A` instead of comparing them.
  It accepts only `(flags6 & 0xF0)` equal to `0x00` (NROM) or `0x40` (MMC3).
  It ignores bytes 7–15, where NES 2.0 keeps mapper 256 and the VT369 console type.
- **Size cap:** Non-system files are limited to 1 MiB (16 × 64 KiB blocks).
- **Read-only driver:** The SD/MMC and FAT16/32 code never writes to the card.
  It issues only init, `CMD12` stop and DMA reads (no `CMD24`/`CMD25`).
- **Firmware updater:** `/GAMES/SDSYSTEM.BIN` bypasses the 1 MiB cap and
  flashes raw NOR from `0x000000` (see [hazards](boot.md#firmware-updater-hazards)).

## Replacement strategy

Preserve the existing directory entry, allocation and original header.
Use a replacement with matching mapper, flags and payload length.
The [injector](../tools/README.md#rom-injection) enforces these constraints.

Use a copy of the image. Never update the original card or flash first.
Do not place an unverified `SDSYSTEM.BIN` inside `/GAMES`.

Selecting a replaced entry reprograms NOR `0x100000–0x1FFFFF` on cache miss.
See [boot](boot.md#staging-and-gametabl-cache) for staging and
[debug](debug.md#de-bricking-spi-nor) for recovery.

Hardware testing confirmed the reference `a6plus.img` card (`/SYS/POTS.DLL`)
and custom FAT16 `/GAMES` boot.
It also confirmed SDHC reads (`$4340–$4347`) and writes (`$4330–$4337`).
Both target `$7A00` WRAM, require `VT_CPU_CTRL=$A1` and ack `VT_SD_DMA_STAT`
bit 0 (`$01`).

Disable PPU rendering (`PPUMASK=$00`) during SD write DMA.
Active scanline fetches contend with the RAM bus, glitching the display and
duplicating 4-byte DMA words.
