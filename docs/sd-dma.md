# SD card sector DMA

How to read and write SDHC sectors with the VT369 SD/MMC controller.
Register definitions live in [vt_sd.toml](../hwref/regs/vt_sd.toml).
Both directions work on a live console through `src/roms/dumper/`.

## Transfer one sector

Initialize the card with commands first, unless your firmware already did.

1. Enable `VT_CPU_FULL`, `MMC3_WRAM_EN` and `VT_MUX_DMA_EN`.
2. Point the DMA at a 512-byte WRAM buffer.
3. Write the 32-bit sector number; byte 3 starts the transfer.
4. Poll `VT_SD_DMA_DONE`, then write `$01` to `VT_SD_DMA_STAT` to acknowledge.

Reads use the `VT_SD_RD_*` registers and writes use `VT_SD_WR_*`.

## Send a command

1. Write the response type to `VT_SD_CMD` and the index to `VT_SD_CTRL`.
2. Write the argument from byte 0 to byte 3.
3. Poll `VT_SD_CMD_DONE` and check `VT_SD_CMD_ERR`.

## Blank the screen while writing

**Set `PPUMASK=$00` during SD write DMA.**
Scanline fetches contend for the RAM bus, which glitches the display and duplicates 4-byte DMA words.

Without a FAT driver, write only into contiguous files that you allocated beforehand.
