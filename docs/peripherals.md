# ADC and serial ports

How to drive the VT369 analog input and its two serial output ports.
Register definitions live in [vt_adc.toml](../hwref/regs/vt_adc.toml), [vt_serial.toml](../hwref/regs/vt_serial.toml) and [vt_gpio.toml](../hwref/regs/vt_gpio.toml).

Every role here comes from [reference dumps](dumps.md).
None are tested on a console, and MAME (R1) only stubs these registers.

## Analog input

One conversion runs like this (R19, R21):

1. Write `$06` or `$07` to `VT_ADC_SETUP0`, then pick an input with `VT_ADC_CHANNEL`.
2. Write `$01`, then `$05`, to `VT_ADC_CTRL`, with a short delay between them.
3. Poll `VT_ADC_START` until it reads 1.
4. Read `VT_ADC_RES_HI` and flip bit 7 to get 0–255.

## Serial transmitter

`VT_SER_CFG`, `VT_SER_DATA` and `VT_SER_STAT` form a transmit-only port (R19, R21).

1. Mux Port B (`$73` in `VT_PINMUX_B`) and clear `VT_MUX_I2C_HW`.
2. Write the setup bytes to `VT_SER_CFG`.
3. Poll `VT_SER_READY` before each byte you write to `VT_SER_DATA`.

Data goes out as pairs: an address byte, then a value byte.

## Legacy 3-wire port

`VT_LGPIO_DATA` sends 16-bit words, MSB first (R18, R21–R23).
`VT_LGPIO_DIR` picks the output pins.

- **Bit-banged:** Set direction `$0D` and clear `VT_LSER_SHIFT`.
  Pull `VT_LGPIO_CS` low, put each bit on `VT_LGPIO_SDA`, and raise `VT_LGPIO_CLK`.
- **Shift hardware:** Set direction `$01` and mode `$06`.
  Write the byte to `VT_SHIFT_FIRST`, then write `VT_BANK6000` eight times.

`VT_BANK6000` is also the [`$6000` bank register](banking.md).
