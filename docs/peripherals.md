# ADC and serial LCD ports

Auxiliary VT369 I/O seen in non-A6Plus [reference dumps](references.md#reference-dumps): an ADC and two serial TFT LCD ports.
A6Plus firmware never uses these blocks (its panel uses a parallel 8080 bus).
Register definitions live in [vt_adc.toml](../hwref/regs/vt_adc.toml), [vt_serial.toml](../hwref/regs/vt_serial.toml) and [vt_gpio.toml](../hwref/regs/vt_gpio.toml).

## Analog input (touch and battery sense)

`240in1ar` ([R19]) reads a 4-wire resistive touch panel on Port D (`$39` X, `$38` Y).
`rtvgc300` (VT389, [R21]) reads channel `$38` to monitor battery supply voltage.

1. Write `$06` or `$07` (undecoded setup) to `VT_ADC_SETUP0`, then select the channel in `VT_ADC_CHANNEL`.
2. Write `VT_ADC_EN` (`$01`) to `VT_ADC_CTRL`, pause briefly, then write `VT_ADC_EN | VT_ADC_START` (`$05`).
3. Poll `VT_ADC_START` in `VT_ADC_CTRL` until it reads 1.
4. Read signed 16-bit `VT_ADC_RES_LO`/`HI`; XOR `VT_ADC_RES_HI` with `$80` to map it to 0–255.

## Serial TFT transmitter (`VT_SER_*`)

`240in1ar` ([R19]) and `rtvgc300` ([R21]) drive `VT_SER_*` before `VT_LCDC_REG*` to init serial RGB TFT panels:

1. Write `$73` (undecoded pin-mux) to `VT_PINMUX_B` and clear `VT_MUX_I2C_HW`.
2. Write undecoded setup bytes (`$D0` then `$9C`/`$92`, or `$9F`/`$97`) to `VT_SER_CFG`.
3. Poll `VT_SER_READY` before each byte written to `VT_SER_DATA`.

Payloads go out as 16-bit `(register, value)` command pairs.

## Legacy 3-wire LCD port

GB-50 ([R18]), `rtvgc300` ([R21]), `denv150` ([R22]) and `lpgm240` ([R23]) send 16-bit LCD commands via `VT_LGPIO_DATA`:

- **Bit-banged:** Set `VT_LGPIO_DIR` to `$0D` (CS, CLK, SDA outputs) and clear `VT_LSER_SHIFT`.
  Pull `VT_LGPIO_CS` low, place each bit on `VT_LGPIO_SDA` and raise `VT_LGPIO_CLK`.
- **Clocked writes:** Set `VT_LGPIO_DIR` to `$01` and `VT_LSER_MODE` to `$06` (undecoded bits).
  Write the byte to `VT_SHIFT_FIRST`, then run `ASL A` and write `VT_BANK6000` eight times.

## Caveats

- All roles carry `dump` evidence and remain unverified on silicon ([todo](todo.md)).
  MAME ([R1]) only stubs these registers.
- Bitfields of `VT_ADC_SETUP0/1`, `VT_SER_CFG` and `VT_LSER_MODE` remain undecoded.
- `VT_BANK6000` doubles as the [`$6000` ROM bank register](banking.md).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R22]: ../hwref/sources.toml "denv150 reference flash dump"
[R23]: ../hwref/sources.toml "lpgm240 reference flash dump"
