; SPU RAM equates for the on-die SPU ROM (spu_rom).
; Every equate must keep an inline ";" comment (da65 ASMINC requirement).
; Roles are read from the ROM code in vt369_mask.bin; none was heard on hardware.
; Main CPU sees $1800-$1FFF at $4800-$4FFF (src/inc/vt_spu.inc).

; --- $0000-$00FF: zero page (cleared at reset) ---
SROM_ZP           = $0000 ; zero-page clear base
SROM_TMR_TMP      = $0056 ; timer reload low while dividing the period by 4
SROM_CMD_PREV     = $0057 ; last SROM_CMD value handled
SROM_PHASE0       = $0058 ; channel 0 pitch accumulator; decodes on carry
SROM_PHASE1       = $0059 ; channel 1 pitch accumulator
SROM_PHASE2       = $005A ; channel 2 pitch accumulator
SROM_PHASE3       = $005B ; channel 3 pitch accumulator
SROM_SYN_PREV     = $005C ; previous SROM_SYN_TRIG for edge detection
SROM_TRIG_PREV    = $005D ; previous SROM_TRIG for edge detection
SROM_SYN_BITS     = $005E ; synth voice bits, shifted out during the IRQ
SROM_CH_BITS      = $005F ; ADPCM channel bits, shifted out during the IRQ
SROM_PTR_LO       = $0080 ; flash pointer low for spu_ldabank_idy
SROM_PTR_HI       = $0081 ; flash pointer high

; --- $1800-$181F: ADPCM decoder slots, 8 bytes per channel (spu_hw.inc) ---
SROM_CH0_LEAD     = $1800 ; channel 0 frame lead byte
SROM_CH0_DATA     = $1801 ; channel 0 current data byte
SROM_CH0_POS      = $1805 ; channel 0 nibble position; host sets $30 to start
SROM_CH1_LEAD     = $1808 ; channel 1 frame lead byte
SROM_CH1_DATA     = $1809 ; channel 1 current data byte
SROM_CH1_POS      = $180D ; channel 1 nibble position
SROM_CH2_LEAD     = $1810 ; channel 2 frame lead byte
SROM_CH2_DATA     = $1811 ; channel 2 current data byte
SROM_CH2_POS      = $1815 ; channel 2 nibble position
SROM_CH3_LEAD     = $1818 ; channel 3 frame lead byte
SROM_CH3_DATA     = $1819 ; channel 3 current data byte
SROM_CH3_POS      = $181D ; channel 3 nibble position

; --- $1828-$187C: synth voice envelopes (synth IRQ only) ---
; Synth decoder slots start at page $18|SROM_SYN_PAGE, offsets $00/$10/$20/$30.
SROM_SYN0_LEVEL   = $1828 ; voice 0 level, counts down; zero ends the voice
SROM_SYN0_PERIOD  = $1829 ; voice 0 envelope ticks per level step
SROM_SYN1_PERIOD  = $182A ; voice 1 envelope ticks per level step
SROM_SYN2_PERIOD  = $182B ; voice 2 envelope ticks per level step
SROM_SYN3_PERIOD  = $182C ; voice 3 envelope ticks per level step
SROM_SYN1_LEVEL   = $1838 ; voice 1 level
SROM_SYN0_COUNT   = $1839 ; voice 0 ticks left before the next level step
SROM_SYN1_COUNT   = $183A ; voice 1 ticks left
SROM_SYN2_COUNT   = $183B ; voice 2 ticks left
SROM_SYN3_COUNT   = $183C ; voice 3 ticks left
SROM_SYN2_LEVEL   = $1858 ; voice 2 level (the release code uses $1848 instead)
SROM_SYN0_STEPS   = $1859 ; voice 0 level steps left in this envelope segment
SROM_SYN1_STEPS   = $185A ; voice 1 level steps left
SROM_SYN2_STEPS   = $185B ; voice 2 level steps left
SROM_SYN3_STEPS   = $185C ; voice 3 level steps left
SROM_SYN3_LEVEL   = $1878 ; voice 3 level (the release code uses $1858 instead)
SROM_SYN0_SEG     = $1879 ; voice 0 offset into the envelope table, step $10
SROM_SYN1_SEG     = $187A ; voice 1 envelope table offset
SROM_SYN2_SEG     = $187B ; voice 2 envelope table offset
SROM_SYN3_SEG     = $187C ; voice 3 envelope table offset

; --- $1840-$184F: decoded samples, summer input (signed, low byte first) ---
SROM_CH0_OUT_LO   = $1840 ; channel 0 sample low
SROM_CH0_OUT_HI   = $1841 ; channel 0 sample high
SROM_CH1_OUT_LO   = $1842 ; channel 1 sample low
SROM_CH1_OUT_HI   = $1843 ; channel 1 sample high
SROM_CH2_OUT_LO   = $1844 ; channel 2 sample low
SROM_CH2_OUT_HI   = $1845 ; channel 2 sample high
SROM_CH3_OUT_LO   = $1846 ; channel 3 sample low
SROM_CH3_OUT_HI   = $1847 ; channel 3 sample high
SROM_SYN0_OUT_LO  = $1848 ; synth voice 0 sample low
SROM_SYN0_OUT_HI  = $1849 ; synth voice 0 sample high
SROM_SYN1_OUT_LO  = $184A ; synth voice 1 sample low
SROM_SYN1_OUT_HI  = $184B ; synth voice 1 sample high
SROM_SYN2_OUT_LO  = $184C ; synth voice 2 sample low
SROM_SYN2_OUT_HI  = $184D ; synth voice 2 sample high
SROM_SYN3_OUT_LO  = $184E ; synth voice 3 sample low
SROM_SYN3_OUT_HI  = $184F ; synth voice 3 sample high

; --- $1860-$186F: flash sample pointers, advanced in place by the IRQ ---
SROM_CH0_PTR_LO   = $1860 ; channel 0 pointer low
SROM_CH0_PTR_MID  = $1861 ; channel 0 pointer middle
SROM_CH0_PTR_BANK = $1862 ; channel 0 pointer bank
SROM_CH1_PTR_LO   = $1864 ; channel 1 pointer low
SROM_CH1_PTR_MID  = $1865 ; channel 1 pointer middle
SROM_CH1_PTR_BANK = $1866 ; channel 1 pointer bank
SROM_BUSY         = $1867 ; 1 while the IRQ runs, else 0
SROM_CH2_PTR_LO   = $1868 ; channel 2 pointer low
SROM_CH2_PTR_MID  = $1869 ; channel 2 pointer middle
SROM_CH2_PTR_BANK = $186A ; channel 2 pointer bank
SROM_TMR_LO       = $186B ; timer reload low, copied to SPU_TMR_LO
SROM_CH3_PTR_LO   = $186C ; channel 3 pointer low
SROM_CH3_PTR_MID  = $186D ; channel 3 pointer middle
SROM_CH3_PTR_BANK = $186E ; channel 3 pointer bank
SROM_TMR_HI       = $186F ; timer reload high, copied to SPU_TMR_HI

; --- $188A-$18DB: controls written by the main CPU ---
SROM_PITCH0       = $188A ; channel 0 pitch: rate = timer * (pitch + 1) / 256
SROM_PITCH1       = $188B ; channel 1 pitch
SROM_PITCH2       = $188C ; channel 2 pitch
SROM_PITCH3       = $188D ; channel 3 pitch
SROM_ENV_RELOAD   = $18A0 ; timer IRQs per envelope tick; reloaded only by an active voice 0
SROM_ENV_DIV      = $18A1 ; envelope tick countdown
SROM_SYN_RELEASE  = $18A2 ; synth voices to release (level - 4 per tick)
SROM_SYN_REL_BITS = $18A3 ; release bits, shifted out at countdown $0B-$08
SROM_TRIG         = $18A4 ; ADPCM channel start bits, rising edge
SROM_ACTIVE       = $18A5 ; ADPCM channel active bits
SROM_STOP         = $18A6 ; ADPCM channel stop bits
SROM_SYN_TRIG     = $18A7 ; synth voice start bits, rising edge
SROM_SYN_ACTIVE   = $18A8 ; synth voice active bits
SROM_SYN_PAGE     = $18A9 ; ORed with $18 into SPU_ADPCM_ADDR_HI for synth voices
SROM_CMD          = $18AB ; command; the main loop acts when it changes
SROM_MODE         = $18AC ; ADPCM output: 0 mono, nonzero stereo
SROM_DSP          = $18AD ; 35 bytes for SPU_DSP_BASE ($2810-$2832)
SROM_ENV_PERIOD0  = $18D0 ; voice 0 envelope periods, $10 per segment
SROM_ENV_PERIOD1  = $18D1 ; voice 1 envelope periods
SROM_ENV_PERIOD2  = $18D2 ; voice 2 envelope periods
SROM_ENV_PERIOD3  = $18D3 ; voice 3 envelope periods
SROM_ENV_STEPS0   = $18D8 ; voice 0 envelope step counts, $10 per segment
SROM_ENV_STEPS1   = $18D9 ; voice 1 envelope step counts
SROM_ENV_STEPS2   = $18DA ; voice 2 envelope step counts
SROM_ENV_STEPS3   = $18DB ; voice 3 envelope step counts

; --- $1900-$1AFF: cleared at reset, otherwise unused by the ROM ---
SROM_CLEAR0       = $1900 ; first cleared page
SROM_CLEAR1       = $1A00 ; second cleared page
