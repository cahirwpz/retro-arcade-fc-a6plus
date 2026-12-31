; Runtime RAM and zero-page equates for the stock menu (bank_7e, bank_7f).
; Every equate must keep an inline ";" comment (da65 ASMINC requirement).
; All roles are observed/inferred from w25q64jv.u3 unless noted otherwise.

; --- $0000-$00FF: Zero page (menu layout) ---
MENU_PPUCTRL    = $000D ; shadow of PPUCTRL ($2000)
MENU_PPUMASK    = $000E ; shadow of PPUMASK ($2001)
MENU_PAGE_ID    = $000F ; current UI screen / page state
MENU_SCROLL_X   = $001A ; horizontal scroll shadow
MENU_SCROLL_Y   = $001B ; vertical scroll shadow
MENU_P1_PAD     = $0029 ; player 1 controller state ($C0 = A+B at boot)
MENU_P1_PREV    = $002A ; player 1 previous frame mask
MENU_P2_PAD     = $002B ; player 2 controller state
MENU_P2_PREV    = $002C ; player 2 previous frame mask
MENU_NMI_MODE   = $002D ; NMI dispatch mode (0=idle, 1=lang, 2=menu, 3=launch)
MENU_PTR_LO     = $0047 ; indirect table pointer low
MENU_PTR_HI     = $0048 ; indirect table pointer high
MENU_TBL_LO     = $004D ; game/entry pointer low
MENU_TBL_HI     = $004E ; game/entry pointer high
MENU_CAT_IDX    = $0053 ; menu category / list index
MENU_WARM_SIG   = $0055 ; warm-boot marker ($5A preserved across RAM clear)
MENU_VBL_WAIT   = $0057 ; frame wait counter decremented by NMI
MENU_LCD_PA_OUT = $0065 ; shadow of VT_GPIO_A_PIN ($4147) during LCD init
MENU_LCD_PB_OUT = $0067 ; shadow of VT_GPIO_B_PIN ($414B) during LCD init
MENU_CHR_OUTER  = $006E ; shadow of VT_CHR_OUTER ($2018)
MENU_I2C_DIR    = $0090 ; shadow of VT_GPIO_B_DIR ($4148) for I2C bit-bang
MENU_I2C_OUT    = $0091 ; shadow of VT_GPIO_B_PIN ($414B) for I2C bit-bang
MENU_I2C_LAST   = $0092 ; I2C byte count minus 1
MENU_I2C_IDX    = $0093 ; I2C byte loop index
MENU_I2C_REG    = $0094 ; I2C target register ($08 probe, $C1 60-byte stubs)
MENU_I2C_LEN    = $0095 ; I2C read length ($3C = 60 bytes)
MENU_I2C_ADDR   = $0096 ; I2C subaddress passed to i2c_read_block
MENU_I2C_ACK    = $0097 ; I2C master ACK flag (1=ACK, 0=NACK on final byte)
MENU_I2C_DELAY  = $009B ; I2C bit-bang delay counter
MENU_I2C_BYTE   = $009C ; I2C shift register byte

; --- $0100-$07FF: Stack, I2C stubs, OAM, and menu state ---
MENU_NMI_VEC    = $0100 ; RAM NMI trampoline (3-byte JMP installed by $F683)
MENU_IRQ_VEC    = $0103 ; RAM IRQ trampoline (3-byte JMP installed by $F69B)
MENU_I2C_BUF    = $0106 ; 60-byte RAM buffer loaded from I2C $E0/$E1 reg $C1
MENU_I2C_PAD    = $0126 ; I2C-loaded subroutine called in read_joypads ($F356)
MENU_I2C_OAM    = $012E ; I2C-loaded subroutine called before OAM DMA ($F3AC)
MENU_I2C_PPU    = $0132 ; I2C-loaded subroutine called for PPUADDR writes
MENU_OAM_SHADOW = $0200 ; 256-byte OAM shadow buffer (also $E13C failure JMP)
MENU_LAUNCH_CFG = $0300 ; 6-byte built-in game launch descriptor
MENU_LAUNCH_RAM = $0320 ; copied built-in game launcher stub (from $EAD2)
MENU_STATE_503  = $0503 ; menu action/selection trigger flag
MENU_SEL_LO     = $051B ; selected game index low byte
MENU_SEL_HI     = $051C ; selected game index high byte
MENU_CUR_BANK   = $0531 ; cached MMC3 PRG bank number ($3C)

; --- $0800-$0FFF: Extended 2 KiB VT36x internal RAM ---
MENU_BANK_STUB  = $0800 ; copied bank-switch stub ($E70E A+B or $EBAD SD)
HANDOFF_NAME    = $0FE0 ; 16-byte SD filename passed to bank $3F loader
MENU_LANG_SEL   = $0FEE ; selected menu language index (0 or 1)
HANDOFF_MODE    = $0FF0 ; SD-mode handoff flag ($A5 checked at $E8BD, $FF set)
HANDOFF_FLAG    = $0FF1 ; secondary SD handoff marker ($FF set at $EB9A)
MENU_SD_ACTIVE  = $0FFB ; non-zero selects SD game launch path ($EB51)
HANDOFF_MAGIC0  = $0FFC ; warm-boot magic byte 0 ($00)
HANDOFF_MAGIC1  = $0FFD ; warm-boot magic byte 1 ($55)
HANDOFF_MAGIC2  = $0FFE ; warm-boot magic byte 2 ($AA)
HANDOFF_MAGIC3  = $0FFF ; warm-boot magic byte 3 ($FF)

; --- $3000-$3FFF: Direct PPU $2000-$2FFF NTRAM mirror (R1, R3; cleared at $F50D) ---
VT_EXT_RAM_3000 = $3000 ; direct PPU $2000-$2FFF NTRAM mirror (cleared during init)
