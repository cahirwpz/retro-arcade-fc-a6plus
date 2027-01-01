# VT3xx SPU (host overview)

How to pick an audio path and control the VT369 SPU (`vt3xx_spu`) from the main CPU.
Shared-RAM and control definitions live in [memory.toml](../hwref/memory.toml) and [vt_sys.toml](../hwref/regs/vt_sys.toml).

- **Call the stock on-die ADPCM driver:** see [spu-rom](spu-rom.md) and [spu-adpcm](spu-adpcm.md).
- **Write custom SPU audio code:** see [spu-core](spu-core.md) (and [spu-adpcm](spu-adpcm.md) for hardware ADPCM).

## Choosing an audio path

**Table 1.** Audio options from the main CPU

| Path | Capabilities | Live A6Plus status |
| --- | --- | --- |
| NES APU | 2A03 channels (no DPCM in ext video, NintendulatorNRS [R14]) | `observed` audible |
| Stock `SPU_ROM` ([spu-rom](spu-rom.md)) | 4-ch one-shot ADPCM from flash; no custom SPU code | `dump` ([R17]); DAC audio open |
| Custom SPU ([spu-core](spu-core.md)) | Raw 16-bit PCM, ADPCM, loops or ring buffers | Core/timer `observed` ([R30], [R31]); DAC open |

## Bus isolation and topology

Both CPUs use separate internal buses bridged only by `VT_SPU_CTRL` and an on-die 2 KiB SRAM.
Main-CPU communication never uses OneBus; OneBus / SPI NOR serves external flash read-only to both cores.
The 10.74 MHz timer, `SPU_PRIV_RAM` and audio MMIO are SPU-private; `SPU_ROM` is shared read-only ([memory-map](memory-map.md#spu)).

```mermaid
flowchart TD
  FLASH["External Flash\n(parallel or SPI NOR)"]
  SROM["2 KiB On-die SPU_ROM\nread-only"]

  CPU["Main CPU\n1.79 / 5.37 MHz"]
  SHRAM["2 KiB Shared SRAM\non-die, not OneBus"]

  subgraph SPUDOM["SPU Private Domain (10.74 MHz)"]
    SPU["SPU Core\nvt3xx_spu"]
    PRIV["6 KiB SPU_PRIV_RAM"]
    TMR["Sample Timer\n10.74 MHz"]
    DEC["ADPCM Decoder"]
    SUM["16-bit Summer"]
    DAC["Stereo 16-bit DACs\nSPU_DAC0 / SPU_DAC1"]
  end

  FLASH -->|"PRG (R)"| CPU
  FLASH -->|"24-bit extdata from VT_BASE (R)"| SPU
  SROM -->|"$1000-$17FF (R)"| CPU
  SROM -->|"$4000-$47FF (R)"| SPU
  CPU -.->|"VT_SPU_CTRL reset/run"| SPU
  CPU <-->|"$4800-$4FFF (R/W)"| SHRAM
  SHRAM <-->|"$1800-$1FFF (R/W)"| SPU
  SPU <-->|"R/W"| PRIV
  SPU -->|"MMIO (W)"| TMR
  TMR -.->|"Timer IRQ"| SPU
  SPU <-->|"MMIO (R/W, uses SPU RAM)"| DEC
  SPU <-->|"MMIO (R/W, uses SPU RAM)"| SUM
  SPU -->|"signed 16-bit PCM (W)"| DAC
```

## Main-CPU hardware bridge

Hardware defines no fixed IPC protocol, FIFO or cross-CPU interrupt.
Both cores communicate strictly by polling software-defined bytes in `VT_SPU_RAM` (`$4800–$4FF7`).

- **Vector order (non-6502):** Top shared-RAM slots are `VT_SPU_VEC_IRQ` (`$4FF8`), `VT_SPU_VEC_NMI` (`$4FFA`) and `VT_SPU_VEC_RESET` (`$4FFC`).
  Always use these names rather than assuming 6502 `NMI / RESET / IRQ` order.
- **Booting `SPU_ROM`:** Hold `VT_SPU_HOLD_RESET`, point `VT_SPU_VEC_*` at `VT_SPU_ROM_*` entries and write `VT_SPU_RUN` ([spu-rom](spu-rom.md)).
- **Booting custom code:** Hold reset, upload code to `VT_SPU_RAM`, set `VT_SPU_VEC_*` and write `VT_SPU_RUN`.
  Larger drivers upload a small loader that copies flash into `SPU_PRIV_RAM` (`dump`, `denv150` [R22]).
- **Sample feeding:** Drivers stream ADPCM from 24-bit flash (`extdata`) or CPU-fed shared-RAM ring buffers.
  Ring buffers dominate VT369 flash dumps (`240in1ar` [R19], `36pcase` [R20]).
- **Tearing:** Guard multi-byte shared counters or pointers with a high/low/high retry-read or handshake flag.

## Caveats

- **Startup port:** Four dumps ([R19]–[R22]) write `$04` to `VT_SPU_2102` before SPU startup (`unconfirmed`).
  Console runs ([R30], [R31]) booted without writing it.
- **Unverified DAC output:** Live speaker audio from `SPU_DAC0_*`/`SPU_DAC1_*` remains [open](todo.md) on A6Plus.
  Non-SPU loaders ([R16], `gb50_150` [R18]) hold `VT_SPU_CTRL = $00` and configure `VT_SYS_4165`.

[R14]: ../hwref/sources.toml "NintendulatorNRS"
[R16]: ../hwref/sources.toml "A6Plus reference flash dump"
[R17]: ../hwref/sources.toml "A6Plus on-die ROM dump"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R20]: ../hwref/sources.toml "36pcase reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R22]: ../hwref/sources.toml "denv150 reference flash dump"
[R30]: ../hwref/sources.toml "A6Plus console run: SPU boot and RAM"
[R31]: ../hwref/sources.toml "A6Plus console run: SPU timer, summer, ADPCM"
