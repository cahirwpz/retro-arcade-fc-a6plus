# SD card sector DMA

How to initialize a 4-bit SD-mode card and transfer 512-byte sectors on VT369.
Register definitions live in [vt_sd.toml](../hwref/regs/vt_sd.toml) and [vt_gpio.toml](../hwref/regs/vt_gpio.toml).

Commands follow the [SD Physical Layer Simplified Specification] (Part 1, §4.2.3, §4.7.4, §4.9; [R12]).
Both commands and sector read/write DMA are `observed` on live A6Plus silicon ([R27], [R28]).

## Sector read and write DMA

Board firmware often leaves the card initialized.
Reading LBA 0 (`$00000000`, valid on SDHC and SDSC) tests whether the card is already live.

1. Enable `VT_CPU_FULL`, `MMC3_WRAM_EN` and `VT_MUX_DMA_EN`.
2. Point `VT_SD_{RD,WR}_RAM_{LO,HI}` at a 512-byte `VT_WRAM` buffer and zero `CFG0`/`CFG1` (undecoded bits).
3. Write the little-endian card address to `LBA0`–`LBA3`: sector LBA for SDHC/SDXC, or `LBA << 9` for SDSC.
4. Wait for `VT_PPU_SYNC` outside `[VT_PPU_SYNC_LO, VT_PPU_SYNC_HI)` (bounded), then write `LBA3` to start DMA.
5. Poll `VT_SD_DMA_DONE` in `VT_SD_DMA_STAT`, then write `VT_SD_DMA_DONE` (W1C) to acknowledge.
6. On writes, also poll `VT_SD_BUSY` in `VT_SD_STAT` until clear (allow ~180 ms for wear-leveling).

**Set `PPUMASK = $00` during write DMA.**
Active scanline fetches contend for RAM, glitching video and duplicating 4-byte DMA words.

```asm
; Write 512 B from $7A00 to card address in sd_arg[0..3] (PPUMASK must be $00).
; Reads use VT_SD_RD_* and skip the final VT_SD_BUSY loop.
    lda #<$7A00
    sta VT_SD_WR_RAM_LO
    lda #>$7A00
    sta VT_SD_WR_RAM_HI
    lda #$00
    sta VT_SD_WR_CFG0
    sta VT_SD_WR_CFG1
    lda sd_arg+0
    sta VT_SD_WR_LBA0
    lda sd_arg+1
    sta VT_SD_WR_LBA1
    lda sd_arg+2
    sta VT_SD_WR_LBA2
    ldx #0                      ; bounded scanline-sync wait
@sync:
    lda VT_PPU_SYNC
    cmp #VT_PPU_SYNC_HI
    bcs @kick
    cmp #VT_PPU_SYNC_LO
    bcc @kick
    dex
    bne @sync
@kick:
    lda sd_arg+3
    sta VT_SD_WR_LBA3           ; triggers 512-byte write DMA
@wait_dma:
    lda VT_SD_DMA_STAT          ; add bounded ~180 ms timeout in production
    and #VT_SD_DMA_DONE
    beq @wait_dma
    sta VT_SD_DMA_STAT          ; W1C acknowledge
@wait_busy:
    lda VT_SD_STAT
    and #VT_SD_BUSY
    bne @wait_busy
```

## Raw SD commands

Write flags to `VT_SD_CMD`, the command index to `VT_SD_CTRL`, and little-endian `VT_SD_ARG0`–`VT_SD_ARG3` (byte 3 triggers).
`VT_SD_CMD` matches the [SD Host Controller Simplified Specification] Command Register bits 4–0.
These bit roles are `unconfirmed`; bits 7–5 and 2 are undecoded:

```text
VT_SD_CMD:
  7  6  5 | 4             | 3           | 2 | 1..0
  ?  ?  ? | CHECK_INDEX   | CHECK_CRC   | ? | RESP_MASK (00=none, 01=136b R2, 10=48b)
```

Poll `VT_SD_CMD_DONE` in `VT_SD_CMD_STAT` and test `VT_SD_CMD_ERR` in `VT_SD_ERR_STAT`.
Read `VT_SD_ERR_CODE` to clear a latched error, and read `VT_SD_RESP0`–`VT_SD_RESP3` in order to drain responses.

## Cold card initialization

Route `VT_PB_SD_MASK` (`VT_GPIO_B_DIR`, `VT_PINMUX_B`) and `VT_PF_SD_MASK` (`VT_GPIO_F_DIR`, `VT_PINMUX_F`).
In `VT_PERIPH_MUX`, clear `VT_MUX_I2C_HW` (shared Port B pins) and set `VT_MUX_SD_EN`.
Select 1-bit slow clock and pulse reset (`VT_SD_TMO_LO = $FF`, `VT_SD_TMO_HI = $EF`; timeout bits undecoded):

```asm
    lda #$00
    sta VT_SD_BUS_WIDTH
    lda #VT_SD_CLK_INIT
    sta VT_SD_CLK_DIV
    lda VT_SD_MODE
    and #<(~VT_SD_MODE_MASK)
    ora #VT_SD_MODE_INIT
    sta VT_SD_MODE
    lda #VT_SD_RESET
    sta VT_SD_RST_CTRL
    lda #$FF
    sta VT_SD_TMO_LO
    lda #$EF
    sta VT_SD_TMO_HI
    lda #$00
    sta VT_SD_RST_CTRL          ; follow with a brief delay (~128 NOPs)
```

Run the SD 2.0+ sequence in Table 1 ([R12] §4.2.3).
Right after `CMD3`, switch the host to `VT_SD_CLK_HS`, `VT_SD_MODE_HS` and `VT_SD_4BIT_HS`.

**Table 1.** Verified SD 2.0+ 4-bit initialization sequence (`observed`, [R27], [R12])

| Step | Command | `VT_SD_CMD` | Argument (hex) | Notes |
| --- | --- | --- | --- | --- |
| 1 | `CMD0` | `$00` | `00000000` | Idle state; no response |
| 2 | `CMD8` | `$0A` | `000001AA` | SD 2.0+ check; abort on `VT_SD_CMD_ERR` |
| 3 | `CMD55` + `ACMD41` | `$1A`, `$02` | `0`, `40FF8000` | Loop until `RESP3` b7=1; `VT_SD_OCR_CCS` = SDHC |
| 4 | `CMD2` | `$01` | `00000000` | Read CID (R2); drain `RESP0`–`RESP3` |
| 5 | `CMD3` | `$1A` | `00000000` | 16-bit RCA in `RESP2` (lo) and `RESP3` (hi) |
| 6 | `CMD7` | `$12` | `RCA << 16` | Select card after HS/4-bit clock switch |
| 7 | `CMD16` | `$1A` | `00000200` | Set 512-byte block length |
| 8 | `CMD55` + `ACMD6` | `$1A`, `$1A` | `RCA << 16`, `2` | Enable 4-bit bus; drain `RESP0`–`RESP3` |

`ACMD41` omits CRC and index checks (`$02`) because R3 carries neither.
A failed `CMD8` also acts as card-detect when no switch pin is wired.

## Caveats

- Without a FAT driver, write only into pre-allocated contiguous files.
- `VT_SD_431D` is a read-only DMA status register whose bit roles remain `unconfirmed`.
- For a full runnable driver, see [sd_mmc.s](../src/roms/dumper/sd_mmc.s) and [sd_write.s](../src/roms/dumper/sd_write.s) (optional reading).

[SD Physical Layer Simplified Specification]: https://www.sdcard.org/downloads/pls/ "SD Association: Physical Layer Simplified Specification (Part 1)"
[SD Host Controller Simplified Specification]: https://www.sdcard.org/downloads/pls/ "SD Association: SD Host Controller Simplified Specification (Part A2)"
[R12]: ../hwref/sources.toml "SD Physical Layer Simplified Specification"
[R27]: ../hwref/sources.toml "A6Plus console run: SD commands and sector DMA"
[R28]: ../hwref/sources.toml "A6Plus console run: full flash dump to SD"
