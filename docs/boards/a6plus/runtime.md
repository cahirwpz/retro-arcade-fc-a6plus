# Stock firmware at run time

Video modes and serial messages of the A6Plus reference firmware (`dump`, [R16]).
See [video](../../video.md), [video-modes](../../video-modes.md) and [uart](../../uart.md) for the VT369 side.

## Video modes

**Table 1.** Video modes observed in the A6Plus reference dump ([R16])

| Code | `VT_EXT_VID0` | `VT_EXT_VID1` | `VT_EXT_VID2` | `VT_PPU_MODE1` |
| --- | --- | --- | --- | --- |
| Launched SD games (`ram_0800:$0D53`) | `$88` | `$00` | `$10` | `$00` |
| Launched built-in games (`bank_7f:$E950`) | `$88` | `$00` | `$00` | `$00` |
| Loader progress screen (`bank_3e:$C334`) | `$10` | `$00` | `$0A` | `$80` |
| 8bpp menu page (`bank_7f:$E85E`, unreachable) | `$32` | `$09` | `$0B` | `$80` |

`bank_3e` uses NTRAM sprites (`$3400–$39FF`, `PPUMASK=$10`).
`bank_3f:palette_dma` sends the split `VT_PPU_COLCOMP` layout from `$0300`.

The firmware never touches `VT_PPU_MODE2`, `VT_BANK_MODE`, `VT_MAPPER_CTRL`, `VT_EXT_ROM_BANK`, `VT_SPR_DMA_HI` or the math unit.

## UART messages

The loader configures UART TX before launching a ROM ([init](init.md)).
It prints these progress codes during boot and flashing:

- **Boot and FAT (`bank_3f:cc65_printf`):** `\r\n`, one dot per SD `ACMD41` retry and FAT16/32 sector metrics.
- **SPI erase (`ram_6000:ram_uart_putc`):** `'6'` (iNES), `'0'` (`SDSYSTEM.BIN`), `'1'` (raw) and `'2'` (done).
- **SPI write and launch:** `'8'` (iNES), `'3'` (raw), `'4'` (page pair done) and `'5'` (`launch_alt`).
- **Unused helper (`bank_3e:uart_hexdump`):** Dead code dumps 256 bytes of `$7A00` in uppercase hex.

[R16]: ../../../hwref/sources.toml "A6Plus reference flash dump"
