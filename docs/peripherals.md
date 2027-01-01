# ADC and serial ports

How to drive the VT369 analog input and its two serial output ports.
Register definitions live in [vt_adc.toml](../hwref/regs/vt_adc.toml), [vt_serial.toml](../hwref/regs/vt_serial.toml) and [vt_gpio.toml](../hwref/regs/vt_gpio.toml).

## Analog input

Reference dumps (`240in1ar` [R19], `rtvgc300` [R21]) run one conversion like this:

1. Write `$06` or `$07` (undecoded setup values) to `VT_ADC_SETUP0`, then pick an input channel in `VT_ADC_CHANNEL`.
2. Write `$01`, pause briefly, then write `$05` (undecoded start bits) to `VT_ADC_CTRL`.
3. Poll `VT_ADC_START` until it reads 1.
4. Read `VT_ADC_RES_HI` and XOR with `$80` to convert signed two's complement to 0–255.

## Serial transmitter

`VT_SER_CFG`, `VT_SER_DATA` and `VT_SER_STAT` form a transmit-only serial port ([R19], [R21]):

1. Write `$73` (undecoded pin-mux value) to `VT_PINMUX_B` and clear `VT_MUX_I2C_HW`.
2. Write the configuration bytes to `VT_SER_CFG`.
3. Poll `VT_SER_READY` before each byte written to `VT_SER_DATA`.

Payloads go out as pairs: an address byte, then a value byte.

## Legacy 3-wire port

`VT_LGPIO_DATA` transmits 16-bit words, MSB first (reference dumps [R18], [R21]–[R23]).
`VT_LGPIO_DIR` selects output pins.

- **Bit-banged:** Set direction `$0D` (CS, CLK, SDA outputs) and clear `VT_LSER_SHIFT`.
  Pull `VT_LGPIO_CS` low, place each bit on `VT_LGPIO_SDA` and raise `VT_LGPIO_CLK`.
- **Shift hardware:** Set direction `$01` and mode `$06` (undecoded shift-mode bits).
  Write the byte to `VT_SHIFT_FIRST`, then write `VT_BANK6000` eight times to clock it out.

## Caveats

- Every role here comes from [reference dumps](references.md#reference-dumps) (`dump` evidence); none is tested on silicon ([todo](todo.md)).
- MAME ([R1]) only stubs these registers.
- `VT_BANK6000` doubles as the [`$6000` ROM bank register](banking.md).

[R1]: ../hwref/sources.toml "MAME VT369 driver"
[R18]: ../hwref/sources.toml "GB-50 reference flash dump"
[R19]: ../hwref/sources.toml "240in1ar reference flash dump"
[R21]: ../hwref/sources.toml "rtvgc300 reference flash dump"
[R23]: ../hwref/sources.toml "lpgm240 reference flash dump"
