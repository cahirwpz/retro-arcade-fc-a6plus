# TF card and SDHC DMA

How to boot `/GAMES` ROMs, use SDHC read/write DMA safely and work with stock cards.
No card image or extracted game content belongs in Git.
Register definitions live in [vt_sd.toml](../../../hwref/regs/vt_sd.toml) and [vt_spi.toml](../../../hwref/regs/vt_spi.toml) ([vt_sd.inc](../../../src/inc/vt_sd.inc), [vt_spi.inc](../../../src/inc/vt_spi.inc)).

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

## Card access from homebrew

The stock loader leaves the card initialized, so your ROM can start [SD DMA](../../sd-dma.md) at once.
`src/roms/dumper/` reads and writes sectors this way on the owner's console.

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
