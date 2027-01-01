# TF card and SDHC DMA

How to boot `/GAMES` ROMs, use SDHC read/write DMA safely and work with stock cards.
No card image or extracted game content belongs in Git.
Register definitions live in [vt_sd.toml](../../../hwref/regs/vt_sd.toml) and [vt_spi.toml](../../../hwref/regs/vt_spi.toml).

## Running homebrew

Format a spare TF card as FAT16/32 without `/SYS/POTS.DLL`, and copy `.NES` files into `/GAMES`.
The cold-boot loader (`bank_3e`) opens a built-in `/GAMES` browser with long-filename (LFN) support.
SD 2.0+ commands (SD spec [R12]) detect cards with no detect pin; hot-insert requires a reset.

- **Header rules:** The loader checks `(flags6 & 0xF0)` for `0x00` ([NROM] or [OneBus]) or `0x40` ([MMC3]).
  It overwrites bytes `0–3` with `NES\x1A` and ignores bytes `7–15`, so NES 2.0 OneBus ROMs boot.
- **Size cap:** Non-system ROMs cannot exceed **1 MiB** (16 × 64 KiB NOR staging blocks).
- **Flash cache:** Selected ROMs stage into NOR `0x100000–0x1FFFFF` and cache by path and name ([boot](boot.md#staging-and-gametabl-cache)).
  Give each new build a distinct filename so the cache does not launch a stale copy.
- **Hazards:** The stock driver never writes to the card, but `/GAMES/SDSYSTEM.BIN` wipes NOR from `0x000000` ([hazards](boot.md#firmware-updater-hazards)).

## Card access from homebrew

The stock loader leaves the card initialized, so launched ROMs can start [SD DMA](../../sd-dma.md) immediately.
Both read and write DMA are `observed` on live A6Plus silicon ([R27], [R28]).

## Stock card layout

With `/SYS/POTS.DLL` present, `bank_3e` sets `HANDOFF_MODE=$A5` for `bank_7f`'s stock SD list (XOR-decoded paths at `0x0E8000`).
Convert a legally obtained CHD with `chdman extractraw` (chdman [R9]).
Hardware runs verified both stock and `/GAMES` boot.

**Table 1.** Reference MAME disk identity ([R1]) and example slot (card map [R2])

| Field | Reference card (`a6plus.chd`) | Example slot (`/BACK/CLTNE.JBQ`) |
| --- | --- | --- |
| Identity / offset | 512 MB; SHA-1 `ce8fb23443008c921c6541e71da37c1dc6a06e5f` | Offset `0x00143000`, contiguous |
| Payload / header | FAT with hidden NES payloads ([R2]) | 65,552 B; iNES mapper 4, 32+32 KiB, H-mirror |

To replace a game, work on a copy of the image.
Keep its directory entry, clusters, size and iNES header intact.
Back up your flash first; see [recovery](../../recovery.md) for de-bricking.

[MMC3]: https://www.nesdev.org/wiki/MMC3 "NESdev Wiki: MMC3"
[NROM]: https://www.nesdev.org/wiki/NROM "NESdev Wiki: NROM"
[OneBus]: https://www.nesdev.org/wiki/NES_2.0_Mapper_256 "NESdev Wiki: NES 2.0 Mapper 256 (OneBus)"
[R1]: ../../../hwref/sources.toml "MAME VT369 driver"
[R2]: ../../../hwref/sources.toml "Private reference card analysis"
[R9]: ../../../hwref/sources.toml "MAME chdman manual"
[R12]: ../../../hwref/sources.toml "SD Physical Layer Simplified Specification"
[R27]: ../../../hwref/sources.toml "A6Plus console run: SD commands and sector DMA"
[R28]: ../../../hwref/sources.toml "A6Plus console run: full flash dump to SD"
