# SD card sector DMA

How to read and write SDHC sectors with the VT369 SD/MMC controller.
Register definitions live in [vt_sd.toml](../hwref/regs/vt_sd.toml).
Both read and write DMA are verified on live A6Plus silicon ([R27], [R28]).

## Transfer one sector

Initialize the card with SD commands first, unless board firmware already left it ready.

1. Enable `VT_CPU_FULL`, `MMC3_WRAM_EN` and `VT_MUX_DMA_EN`.
2. Point the DMA buffer register at a 512-byte region in `VT_WRAM`.
3. Write the 32-bit LBA sector number; writing byte 3 starts the transfer.
4. Poll `VT_SD_DMA_DONE`, then write `$01` to `VT_SD_DMA_STAT` to acknowledge.

Reads use the `VT_SD_RD_*` registers and writes use `VT_SD_WR_*`.

## Send a command

1. Write the response type to `VT_SD_CMD` and the command index to `VT_SD_CTRL`.
2. Write the 32-bit argument from `VT_SD_ARG0` through `VT_SD_ARG3` (byte 3 triggers).
3. Poll `VT_SD_CMD_DONE` in `VT_SD_CMD_STAT` and check `VT_SD_CMD_ERR` in `VT_SD_ERR_STAT`.

## Blank the screen while writing

**Set `PPUMASK=$00` during SD write DMA.**
Scanline fetches contend for the RAM bus, glitching the display and duplicating 4-byte DMA words.

Without a FAT driver, write only into pre-allocated contiguous files.

[R27]: ../hwref/sources.toml "A6Plus console run: SD commands and sector DMA"
[R28]: ../hwref/sources.toml "A6Plus console run: full flash dump to SD"
