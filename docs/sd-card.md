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

The firmware maps menu entries to existing payloads. Its exact lookup
rules still need verification on a live console. Adding files may not
add menu entries.

## Replacement strategy

Preserve the existing directory entry, allocation and original header.
Use a replacement with matching mapper, flags and payload length.
The [injector](../tools/README.md#rom-injection) enforces these constraints.

Use a copy of the image. Never update the original card or flash first.

The stock loader may write internal NOR when selecting a replaced entry.
No injection has yet been confirmed on the physical console.
