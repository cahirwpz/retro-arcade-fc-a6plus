; Runtime RAM and zero-page equates for the cc65 TF-card loader (banks $3A-$3F).
; Every equate must keep an inline ";" comment (da65 ASMINC requirement).
; All roles are observed/inferred from w25q64jv.u3 unless noted otherwise.

; --- $0000-$00FF: Zero page (cc65 loader layout) ---
LDR_LCD_PA_DIR  = $0004 ; shadow of VT_GPIO_A_DIR ($4144) during LCD init
LDR_LCD_PA_OUT  = $0005 ; shadow of VT_GPIO_A_OUT ($4147) during LCD init
LDR_LCD_PB_DIR  = $0006 ; shadow of VT_GPIO_B_DIR ($4148) during LCD init
LDR_LCD_PB_OUT  = $0007 ; shadow of VT_GPIO_B_OUT ($414B) during LCD init
CC65_SP_LO      = $0010 ; cc65 C parameter stack pointer low ($0800 initial)
CC65_SP_HI      = $0011 ; cc65 C parameter stack pointer high
CC65_PTR1_LO    = $0018 ; relocator / cc65 source pointer low
CC65_PTR1_HI    = $0019 ; relocator / cc65 source pointer high
CC65_PTR2_LO    = $001A ; relocator / cc65 destination pointer low
CC65_PTR2_HI    = $001B ; relocator / cc65 destination pointer high
LDR_PPUCTRL     = $002A ; shadow of PPUCTRL ($2000)
LDR_PPUMASK     = $002B ; shadow of PPUMASK ($2001)
LDR_BANK0_CACHE = $002E ; cached PRG bank for $8000-$9FFF ($3C initial)
LDR_BANK1_CACHE = $002F ; cached PRG bank for $A000-$BFFF ($3D initial)
LDR_NMI_FLAGS   = $0031 ; NMI task flags (bit 7 OAM DMA, bit 6 PPU update)
LDR_SD_PTR_LO   = $0066 ; SD sector buffer pointer low
LDR_SD_PTR_HI   = $0067 ; SD sector buffer pointer high
LDR_SPI_ADDR0   = $0070 ; SPI flash target address low
LDR_SPI_ADDR1   = $0071 ; SPI flash target address mid
LDR_SPI_ADDR2   = $0072 ; SPI flash target address high / 64 KiB block
LDR_BASE_HI_TMP = $0073 ; temporary shift byte for VT_BASE_HI ($4161)

; --- $0100-$07FF: Stack, OAM, copied cc65 helpers, and BSS ---
LDR_NMI_VEC     = $0100 ; RAM NMI trampoline (initialized from $F7BF)
LDR_IRQ_VEC     = $0103 ; RAM IRQ trampoline (initialized from $F7C2)
LDR_OAM_SHADOW  = $0200 ; 256-byte OAM shadow buffer
LDR_RAM_STUB    = $0400 ; 48-byte copied helper block (from $F69D)
LDR_BSS_START   = $0430 ; zeroed BSS region ($0430-$04F5 cleared by $E38E)
LDR_PRG_SIZE_ID = $04D7 ; loaded iNES PRG size index into $0E26/$0E66 tables
LDR_CHR_SIZE_ID = $04D8 ; loaded iNES CHR size index into $0E26/$0E7B tables
LDR_MIRROR_CFG  = $04D9 ; loaded iNES mirroring / mapper config byte
LDR_ARGC        = $04E6 ; cc65 main() argc slot
LDR_ARGV        = $04E8 ; cc65 main() argv slot

; --- $0800-$0FFF: Extended 2 KiB VT36x RAM (relocated SPI flasher + handoff) ---
LDR_SPI_RAM     = $0800 ; relocated SPI NOR flasher & launch code ($0800-$0F70)
LDR_HDR_BASE_LO = $08D4 ; saved $FFF4 byte (menu base low for VT_BASE_LO)
LDR_HDR_BASE_HI = $08D5 ; saved $FFF5 byte (menu base high for VT_BASE_HI)
LDR_HDR_SLOT    = $08D6 ; saved $FFF6 byte ($10 = staging slot base block)
LDR_HDR_RESV    = $08D7 ; saved $FFF7 byte ($10)
HANDOFF_NAME    = $0FE0 ; 16-byte SD filename (SYS/POTS.DLL on cold $F6E2)
HANDOFF_MODE    = $0FF0 ; menu handoff marker ($FF when launched from menu)

; --- $5000-$53FF: VT36x extended palette/attribute RAM (written at $C37E) ---
VT_EXT_PAL_5000 = $5000 ; 256-byte extended palette/attribute RAM bank 0
VT_EXT_PAL_5200 = $5200 ; 256-byte extended palette/attribute RAM bank 1

; --- $6000-$7FFF: 8 KiB WRAM (relocated FAT/SD library and cc65 runtime) ---
LDR_WRAM_LIB    = $6000 ; relocated library code ($6000-$7239 from bank $3B)
LDR_WRAM_CRT    = $723A ; relocated cc65 runtime ($723A-$79E7 from bank $3A)
