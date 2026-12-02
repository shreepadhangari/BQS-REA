# BQ76952 Data Memory Parameter Map (`0x9180–0x9344` + Private `map.bcfgx` Regions)

> **Note on Encrypted `.bcfgx` Files:** Parameter names, subclasses, descriptions, and block base offsets were extracted from unencrypted `tooltips.html` & `map.bcfgx`; individual addresses, types, defaults, and bounds were verified against TI `SLUUBY2B` / `SLUC701` and checked byte-for-byte against `map.bcfgx`.

| Addr | Class | Subclass | Parameter | Type | Width | Scale / Offset | Unit | Default | Min..Max | Provenance |
|---|---|---|---|---|---|---|---|---|---|---|
| `0x9180` | Calibration | Voltage | Cell 1 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9182` | Calibration | Voltage | Cell 2 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9184` | Calibration | Voltage | Cell 3 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9186` | Calibration | Voltage | Cell 4 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9188` | Calibration | Voltage | Cell 5 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x918A` | Calibration | Voltage | Cell 6 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x918C` | Calibration | Voltage | Cell 7 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x918E` | Calibration | Voltage | Cell 8 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9190` | Calibration | Voltage | Cell 9 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9192` | Calibration | Voltage | Cell 10 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9194` | Calibration | Voltage | Cell 11 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9196` | Calibration | Voltage | Cell 12 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x9198` | Calibration | Voltage | Cell 13 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x919A` | Calibration | Voltage | Cell 14 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x919C` | Calibration | Voltage | Cell 15 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x919E` | Calibration | Voltage | Cell 16 Gain | `I2` | 2 B | 1.0 |  | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x91A0` | Calibration | Voltage | Pack Gain | `U2` | 2 B | 1.0 |  | `0` | `0..65535` | `verified_from_ti_documentation` |
| `0x91A2` | Calibration | Voltage | TOS Gain | `U2` | 2 B | 1.0 |  | `0` | `0..65535` | `verified_from_ti_documentation` |
| `0x91A4` | Calibration | Voltage | LD Gain | `U2` | 2 B | 1.0 |  | `0` | `0..65535` | `verified_from_ti_documentation` |
| `0x91A6` | Calibration | Voltage | ADC Gain | `U2` | 2 B | 1.0 |  | `0` | `0..65535` | `partially_verified` |
| `0x91A8` | Calibration | Current | CC Gain | `F4` | 4 B | 1.0 |  | `7.4768` | `0.01..1000.0` | `verified_from_ti_documentation` |
| `0x91AC` | Calibration | Current | Capacity Gain | `F4` | 4 B | 1.0 |  | `2230042.463` | `2982.62..419304600.0` | `verified_from_ti_documentation` |
| `0x91B0` | Calibration | Vcell Offset | Vcell Offset | `I2` | 2 B | 1.0 | mV | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x91B2` | Calibration | V Divider Offset | Vdiv Offset | `I2` | 2 B | 1.0 | userV | `0` | `-32767..32767` | `verified_from_ti_documentation` |
| `0x91C6` | Calibration | Current Offset | Coulomb Counter Offset Samples | `U2` | 2 B | 1.0 |  | `64` | `0..65535` | `verified_from_ti_documentation` |
| `0x91C8` | Calibration | Current Offset | Board Offset | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91CA` | Calibration | Temperature | Internal Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91CB` | Calibration | Temperature | CFETOFF Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91CC` | Calibration | Temperature | DFETOFF Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91CD` | Calibration | Temperature | ALERT Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91CE` | Calibration | Temperature | TS1 Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91CF` | Calibration | Temperature | TS2 Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91D0` | Calibration | Temperature | TS3 Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91D1` | Calibration | Temperature | HDQ Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91D2` | Calibration | Temperature | DCHG Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91D3` | Calibration | Temperature | DDSG Temp Offset | `I1` | 1 B | 0.1 | °C | `0` | `-12.8..12.7` | `verified_from_ti_documentation` |
| `0x91D4` | Calibration | CUV | CUV Threshold Override | `H2` | 2 B | 1.0 | hex | `0xffff` | `0..65535` | `verified_from_ti_documentation` |
| `0x91D6` | Calibration | COV | COV Threshold Override | `H2` | 2 B | 1.0 | hex | `0xffff` | `0..65535` | `verified_from_ti_documentation` |
| `0x91E0` | System Data | Integrity | Config RAM Signature | `H2` | 2 B | 1.0 | hex | `0x0` | `0..32767` | `verified_from_ti_documentation` |
| `0x91E2` | Calibration | Internal Temp Model | Int Gain | `I2` | 2 B | 1.0 |  | `-12143` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91E4` | Calibration | Internal Temp Model | Int base offset | `I2` | 2 B | 1.0 |  | `6232` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91E6` | Calibration | Internal Temp Model | Int Maximum AD | `I2` | 2 B | 1.0 |  | `16383` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91E8` | Calibration | Internal Temp Model | Int Maximum Temp | `I2` | 2 B | 0.1 | °C | `637.9` | `-3276.8..3276.7` | `verified_from_ti_documentation` |
| `0x91EA` | Calibration | 18K Temperature Model | Coeff a1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91EC` | Calibration | 18K Temperature Model | Coeff a2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91EE` | Calibration | 18K Temperature Model | Coeff a3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91F0` | Calibration | 18K Temperature Model | Coeff a4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91F2` | Calibration | 18K Temperature Model | Coeff a5 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91F4` | Calibration | 18K Temperature Model | Coeff b1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91F6` | Calibration | 18K Temperature Model | Coeff b2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91F8` | Calibration | 18K Temperature Model | Coeff b3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91FA` | Calibration | 18K Temperature Model | Coeff b4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91FC` | Calibration | 18K Temperature Model | Adc0 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x91FE` | Calibration | 180K Temperature Model | Coeff a1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9200` | Calibration | 180K Temperature Model | Coeff a2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9202` | Calibration | 180K Temperature Model | Coeff a3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9204` | Calibration | 180K Temperature Model | Coeff a4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9206` | Calibration | 180K Temperature Model | Coeff a5 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9208` | Calibration | 180K Temperature Model | Coeff b1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x920A` | Calibration | 180K Temperature Model | Coeff b2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x920C` | Calibration | 180K Temperature Model | Coeff b3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x920E` | Calibration | 180K Temperature Model | Coeff b4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9210` | Calibration | 180K Temperature Model | Adc0 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9216` | Calibration | Custom Temperature Model | Coeff a1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9218` | Calibration | Custom Temperature Model | Coeff a2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x921A` | Calibration | Custom Temperature Model | Coeff a3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x921C` | Calibration | Custom Temperature Model | Coeff a4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x921E` | Calibration | Custom Temperature Model | Coeff a5 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9220` | Calibration | Custom Temperature Model | Coeff b1 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9222` | Calibration | Custom Temperature Model | Coeff b2 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9224` | Calibration | Custom Temperature Model | Coeff b3 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9226` | Calibration | Custom Temperature Model | Coeff b4 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9228` | Calibration | Custom Temperature Model | Rc0 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x922A` | Calibration | Custom Temperature Model | Adc0 | `I2` | 2 B | 1.0 |  | `0` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x922D` | Calibration | Current Deadband | Coulomb Counter Deadband | `U1` | 1 B | 1.0 | 234nV step | `9` | `0..255` | `verified_from_ti_documentation` |
| `0x9231` | Settings | Fuse | Min Blow Fuse Voltage | `I2` | 2 B | 1.0 | 10mV | `5000` | `0..32767` | `verified_from_ti_documentation` |
| `0x9233` | Settings | Fuse | Fuse Blow Timeout | `U1` | 1 B | 1.0 | s | `30` | `0..255` | `verified_from_ti_documentation` |
| `0x9234` | Settings | Configuration | Power Config | `H2` | 2 B | 1.0 | bitfield | `0x2982` | `0..16383` | `verified_from_ti_documentation` |
| `0x9236` | Settings | Configuration | REG12 Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x9237` | Settings | Configuration | REG0 Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..1` | `verified_from_ti_documentation` |
| `0x9238` | Settings | Configuration | HWD Regulator Options | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..63` | `verified_from_ti_documentation` |
| `0x9239` | Settings | Configuration | Comm Type | `H1` | 1 B | 1.0 | hex | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x923A` | Settings | Configuration | I2C Address | `H1` | 1 B | 1.0 | hex | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x923C` | Settings | Configuration | SPI Configuration | `H1` | 1 B | 1.0 | bitfield | `0x20` | `0..96` | `verified_from_ti_documentation` |
| `0x923D` | Settings | Configuration | Comm Idle Time | `U1` | 1 B | 1.0 | s | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x923F` | Power | Shutdown | Shutdown Cell Voltage | `I2` | 2 B | 1.0 | mV | `0` | `0..5500` | `verified_from_ti_documentation` |
| `0x9241` | Power | Shutdown | Shutdown Stack Voltage | `I2` | 2 B | 1.0 | 10mV | `600` | `0..32767` | `verified_from_ti_documentation` |
| `0x9243` | Power | Shutdown | Low V Shutdown Delay | `U1` | 1 B | 1.0 | s | `1` | `0..63` | `verified_from_ti_documentation` |
| `0x9244` | Power | Shutdown | Shutdown Temperature | `U1` | 1 B | 1.0 | °C | `85` | `0..150` | `verified_from_ti_documentation` |
| `0x9245` | Power | Shutdown | Shutdown Temperature Delay | `U1` | 1 B | 1.0 | s | `5` | `0..254` | `verified_from_ti_documentation` |
| `0x9248` | Power | Sleep | Sleep Current | `I2` | 2 B | 1.0 | mA | `20` | `0..32767` | `verified_from_ti_documentation` |
| `0x924A` | Power | Sleep | Voltage Time | `U1` | 1 B | 1.0 | s | `5` | `1..255` | `verified_from_ti_documentation` |
| `0x924B` | Power | Sleep | Wake Comparator Current | `I2` | 2 B | 1.0 | mA | `500` | `500..32767` | `verified_from_ti_documentation` |
| `0x924D` | Power | Sleep | Sleep Hysteresis Time | `U1` | 1 B | 1.0 | s | `10` | `0..255` | `verified_from_ti_documentation` |
| `0x924E` | Power | Sleep | Sleep Charger Voltage Threshold | `I2` | 2 B | 1.0 | 10mV | `2000` | `0..32767` | `verified_from_ti_documentation` |
| `0x9250` | Power | Sleep | Sleep Charger PACK-TOS Delta | `I2` | 2 B | 1.0 | 10mV | `200` | `0..32767` | `verified_from_ti_documentation` |
| `0x9252` | Power | Shutdown | FET Off Delay | `U1` | 1 B | 1.0 | 0.25s step | `0` | `0..127` | `verified_from_ti_documentation` |
| `0x9253` | Power | Shutdown | Shutdown Command Delay | `U1` | 1 B | 1.0 | 0.25s step | `0` | `0..254` | `verified_from_ti_documentation` |
| `0x9254` | Power | Shutdown | Auto Shutdown Time | `U1` | 1 B | 1.0 | min | `0` | `0..250` | `verified_from_ti_documentation` |
| `0x9255` | Power | Shutdown | RAM Fail Shutdown Time | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x9256` | Security | Settings | Security Settings | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..7` | `verified_from_ti_documentation` |
| `0x9257` | Security | Keys | Unseal Key Step 1 | `H2` | 2 B | 1.0 | hex | `0x414` | `0..65535` | `verified_from_ti_documentation` |
| `0x9259` | Security | Keys | Unseal Key Step 2 | `H2` | 2 B | 1.0 | hex | `0x3672` | `0..65535` | `verified_from_ti_documentation` |
| `0x925B` | Security | Keys | Full Access Key Step 1 | `H2` | 2 B | 1.0 | hex | `0xffff` | `0..65535` | `verified_from_ti_documentation` |
| `0x925D` | Security | Keys | Full Access Key Step 2 | `H2` | 2 B | 1.0 | hex | `0xffff` | `0..65535` | `verified_from_ti_documentation` |
| `0x925F` | Settings | Protection | Protection Configuration | `H2` | 2 B | 1.0 | bitfield | `0x2` | `0..2047` | `verified_from_ti_documentation` |
| `0x9261` | Settings | Protection | Enabled Protections A | `H1` | 1 B | 1.0 | bitfield | `0x88` | `0..252` | `verified_from_ti_documentation` |
| `0x9262` | Settings | Protection | Enabled Protections B | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..247` | `verified_from_ti_documentation` |
| `0x9263` | Settings | Protection | Enabled Protections C | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..246` | `verified_from_ti_documentation` |
| `0x9265` | Settings | Protection | CHG FET Protections A | `H1` | 1 B | 1.0 | bitfield | `0x98` | `0..255` | `verified_from_ti_documentation` |
| `0x9266` | Settings | Protection | CHG FET Protections B | `H1` | 1 B | 1.0 | bitfield | `0xd5` | `0..213` | `verified_from_ti_documentation` |
| `0x9267` | Settings | Protection | CHG FET Protections C | `H1` | 1 B | 1.0 | bitfield | `0x56` | `0..86` | `verified_from_ti_documentation` |
| `0x9269` | Settings | Protection | DSG FET Protections A | `H1` | 1 B | 1.0 | bitfield | `0xe4` | `0..255` | `verified_from_ti_documentation` |
| `0x926A` | Settings | Protection | DSG FET Protections B | `H1` | 1 B | 1.0 | bitfield | `0xe6` | `0..230` | `verified_from_ti_documentation` |
| `0x926B` | Settings | Protection | DSG FET Protections C | `H1` | 1 B | 1.0 | bitfield | `0xe2` | `0..226` | `verified_from_ti_documentation` |
| `0x926D` | Settings | Alarm | Default Alarm Mask | `H2` | 2 B | 1.0 | bitfield | `0xf800` | `0..65535` | `verified_from_ti_documentation` |
| `0x926F` | Settings | Alarm | SF Alert Mask A | `H1` | 1 B | 1.0 | bitfield | `0xfc` | `0..255` | `verified_from_ti_documentation` |
| `0x9270` | Settings | Alarm | SF Alert Mask B | `H1` | 1 B | 1.0 | bitfield | `0xf7` | `0..255` | `verified_from_ti_documentation` |
| `0x9271` | Settings | Alarm | SF Alert Mask C | `H1` | 1 B | 1.0 | bitfield | `0xf4` | `0..255` | `verified_from_ti_documentation` |
| `0x9273` | Settings | Protection | Body Diode Threshold | `I2` | 2 B | 1.0 | mA | `50` | `0..32767` | `verified_from_ti_documentation` |
| `0x9275` | Protections | CUV | Threshold | `U1` | 1 B | 1.0 | 50.6mV step | `49` | `20..80` | `verified_from_ti_documentation` |
| `0x9276` | Protections | CUV | Delay | `U2` | 2 B | 1.0 | 3.3ms step | `74` | `1..2047` | `verified_from_ti_documentation` |
| `0x9278` | Protections | COV | Threshold | `U1` | 1 B | 1.0 | 50.6mV step | `84` | `20..108` | `verified_from_ti_documentation` |
| `0x9279` | Protections | COV | Delay | `U2` | 2 B | 1.0 | 3.3ms step | `74` | `1..2047` | `verified_from_ti_documentation` |
| `0x927B` | Protections | CUV | Recovery Hysteresis | `U1` | 1 B | 1.0 | 50.6mV step | `2` | `1..20` | `verified_from_ti_documentation` |
| `0x927C` | Protections | COV | Recovery Hysteresis | `U1` | 1 B | 1.0 | 50.6mV step | `2` | `1..20` | `verified_from_ti_documentation` |
| `0x927D` | Protections | COVL | Latch Limit | `U1` | 1 B | 1.0 |  | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x927E` | Protections | COVL | Counter Dec Delay | `U1` | 1 B | 1.0 | s | `10` | `0..255` | `verified_from_ti_documentation` |
| `0x927F` | Protections | COVL | Recovery Time | `U1` | 1 B | 1.0 | s | `15` | `0..255` | `verified_from_ti_documentation` |
| `0x9280` | Protections | OCC | Threshold | `U1` | 1 B | 1.0 | 2mV sense step | `2` | `2..62` | `verified_from_ti_documentation` |
| `0x9281` | Protections | OCC | Delay | `U1` | 1 B | 1.0 | 3.3ms step | `4` | `1..127` | `verified_from_ti_documentation` |
| `0x9282` | Protections | OCD1 | Threshold | `U1` | 1 B | 1.0 | 2mV sense step | `4` | `2..100` | `verified_from_ti_documentation` |
| `0x9283` | Protections | OCD1 | Delay | `U1` | 1 B | 1.0 | 3.3ms step | `1` | `1..127` | `verified_from_ti_documentation` |
| `0x9284` | Protections | OCD2 | Threshold | `U1` | 1 B | 1.0 | 2mV sense step | `15` | `2..100` | `verified_from_ti_documentation` |
| `0x9285` | Protections | OCD2 | Delay | `U1` | 1 B | 1.0 | 3.3ms step | `1` | `1..127` | `verified_from_ti_documentation` |
| `0x9286` | Protections | SCD | Threshold | `U1` | 1 B | 1.0 | index (10..500 mV LUT) | `0` | `0..15` | `verified_from_ti_documentation` |
| `0x9287` | Protections | SCD | Delay | `U1` | 1 B | 1.0 | 15us step | `2` | `1..31` | `verified_from_ti_documentation` |
| `0x9288` | Protections | OCC | Recovery Threshold | `I2` | 2 B | 1.0 | mA | `-200` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x928A` | Protections | OCD3 | Threshold | `I2` | 2 B | 1.0 | userA | `-4000` | `-32768..0` | `verified_from_ti_documentation` |
| `0x928C` | Protections | OCD3 | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x928D` | Protections | OCD | Recovery Threshold | `I2` | 2 B | 1.0 | mA | `200` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x928F` | Protections | OCDL | Latch Limit | `U1` | 1 B | 1.0 |  | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x9290` | Protections | OCDL | Counter Dec Delay | `U1` | 1 B | 1.0 | s | `10` | `0..255` | `verified_from_ti_documentation` |
| `0x9291` | Protections | OCDL | Recovery Time | `U1` | 1 B | 1.0 | s | `15` | `0..255` | `verified_from_ti_documentation` |
| `0x9292` | Protections | OCDL | Recovery Threshold | `I2` | 2 B | 1.0 | mA | `200` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x9294` | Protections | SCD | Recovery Time | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x9295` | Protections | SCDL | Latch Limit | `U1` | 1 B | 1.0 |  | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x9296` | Protections | SCDL | Counter Dec Delay | `U1` | 1 B | 1.0 | s | `10` | `0..255` | `verified_from_ti_documentation` |
| `0x9297` | Protections | SCDL | Recovery Time | `U1` | 1 B | 1.0 | s | `15` | `0..255` | `verified_from_ti_documentation` |
| `0x9298` | Protections | SCDL | Recovery Threshold | `I2` | 2 B | 1.0 | mA | `200` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x929A` | Protections | OTC | Threshold | `I1` | 1 B | 1.0 | °C | `60` | `-40..120` | `verified_from_ti_documentation` |
| `0x929B` | Protections | OTC | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x929C` | Protections | OTC | Recovery | `I1` | 1 B | 1.0 | °C | `55` | `-40..120` | `verified_from_ti_documentation` |
| `0x929D` | Protections | OTD | Threshold | `I1` | 1 B | 1.0 | °C | `60` | `-40..120` | `verified_from_ti_documentation` |
| `0x929E` | Protections | OTD | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x929F` | Protections | OTD | Recovery | `I1` | 1 B | 1.0 | °C | `55` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A0` | Protections | OTF | Threshold | `I1` | 1 B | 1.0 | °C | `80` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A1` | Protections | OTF | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92A2` | Protections | OTF | Recovery | `I1` | 1 B | 1.0 | °C | `65` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A3` | Protections | OTINT | Threshold | `I1` | 1 B | 1.0 | °C | `85` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A4` | Protections | OTINT | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92A5` | Protections | OTINT | Recovery | `I1` | 1 B | 1.0 | °C | `80` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A6` | Protections | UTC | Threshold | `I1` | 1 B | 1.0 | °C | `0` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A7` | Protections | UTC | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92A8` | Protections | UTC | Recovery | `I1` | 1 B | 1.0 | °C | `5` | `-40..120` | `verified_from_ti_documentation` |
| `0x92A9` | Protections | UTD | Threshold | `I1` | 1 B | 1.0 | °C | `0` | `-40..120` | `verified_from_ti_documentation` |
| `0x92AA` | Protections | UTD | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92AB` | Protections | UTD | Recovery | `I1` | 1 B | 1.0 | °C | `5` | `-40..120` | `verified_from_ti_documentation` |
| `0x92AC` | Protections | UTINT | Threshold | `I1` | 1 B | 1.0 | °C | `-20` | `-40..120` | `verified_from_ti_documentation` |
| `0x92AD` | Protections | UTINT | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92AE` | Protections | UTINT | Recovery | `I1` | 1 B | 1.0 | °C | `-15` | `-40..120` | `verified_from_ti_documentation` |
| `0x92AF` | Protections | Recovery | Time | `U1` | 1 B | 1.0 | s | `3` | `0..255` | `verified_from_ti_documentation` |
| `0x92B0` | Protections | OCC | PACK-TOS Delta | `I2` | 2 B | 1.0 | 10mV | `200` | `10..8500` | `verified_from_ti_documentation` |
| `0x92B2` | Protections | HWD | Delay | `U2` | 2 B | 1.0 | s | `60` | `0..65535` | `verified_from_ti_documentation` |
| `0x92B4` | Protections | Load Detect | Active Time | `U1` | 1 B | 1.0 | s | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x92B5` | Protections | Load Detect | Retry Delay | `U1` | 1 B | 1.0 | s | `50` | `1..255` | `verified_from_ti_documentation` |
| `0x92B6` | Protections | Load Detect | Timeout | `U2` | 2 B | 1.0 | hr | `1` | `0..65535` | `verified_from_ti_documentation` |
| `0x92BA` | Protections | PTO | Charge Threshold | `I2` | 2 B | 1.0 | mA | `250` | `0..32767` | `verified_from_ti_documentation` |
| `0x92BC` | Protections | PTO | Delay | `U2` | 2 B | 1.0 | s | `1800` | `0..65535` | `verified_from_ti_documentation` |
| `0x92BE` | Protections | PTO | Reset | `I2` | 2 B | 1.0 | userAh | `2` | `0..32767` | `verified_from_ti_documentation` |
| `0x92C0` | Settings | Permanent Failure | Enabled PF A | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92C1` | Settings | Permanent Failure | Enabled PF B | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92C2` | Settings | Permanent Failure | Enabled PF C | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92C3` | Settings | Permanent Failure | Enabled PF D | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..1` | `verified_from_ti_documentation` |
| `0x92C4` | Settings | Alarm | PF Alert Mask A | `H1` | 1 B | 1.0 | bitfield | `0x5f` | `0..255` | `verified_from_ti_documentation` |
| `0x92C5` | Settings | Alarm | PF Alert Mask B | `H1` | 1 B | 1.0 | bitfield | `0x9f` | `0..255` | `verified_from_ti_documentation` |
| `0x92C6` | Settings | Alarm | PF Alert Mask C | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92C7` | Settings | Alarm | PF Alert Mask D | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..1` | `verified_from_ti_documentation` |
| `0x92C8` | Permanent Fail | CUDEP | Threshold | `I2` | 2 B | 1.0 | mV | `1500` | `0..5500` | `verified_from_ti_documentation` |
| `0x92CA` | Permanent Fail | CUDEP | Delay | `U1` | 1 B | 1.0 | s | `2` | `0..255` | `verified_from_ti_documentation` |
| `0x92CB` | Permanent Fail | SUV | Threshold | `I2` | 2 B | 1.0 | mV | `2200` | `0..5500` | `verified_from_ti_documentation` |
| `0x92CD` | Permanent Fail | SUV | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92CE` | Permanent Fail | SOV | Threshold | `I2` | 2 B | 1.0 | mV | `4500` | `0..5500` | `verified_from_ti_documentation` |
| `0x92D0` | Permanent Fail | SOV | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92D1` | Permanent Fail | TOS | Threshold | `I2` | 2 B | 1.0 | mV | `500` | `0..5500` | `verified_from_ti_documentation` |
| `0x92D3` | Permanent Fail | TOS | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92D4` | Permanent Fail | SOCC | Threshold | `I2` | 2 B | 1.0 | userA | `10000` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x92D6` | Permanent Fail | SOCC | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92D7` | Permanent Fail | SOCD | Threshold | `I2` | 2 B | 1.0 | userA | `-10000` | `-32768..32767` | `verified_from_ti_documentation` |
| `0x92D9` | Permanent Fail | SOCD | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92DA` | Permanent Fail | SOT | Threshold | `I1` | 1 B | 1.0 | °C | `65` | `-40..120` | `verified_from_ti_documentation` |
| `0x92DB` | Permanent Fail | SOT | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92DC` | Permanent Fail | SOTF | Threshold | `I1` | 1 B | 1.0 | °C | `85` | `-40..120` | `verified_from_ti_documentation` |
| `0x92DD` | Permanent Fail | SOTF | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92DE` | Permanent Fail | VIMR | Check Voltage | `I2` | 2 B | 1.0 | mV | `3500` | `0..5500` | `verified_from_ti_documentation` |
| `0x92E0` | Permanent Fail | VIMR | Max Relax Current | `I2` | 2 B | 1.0 | mA | `10` | `0..32767` | `verified_from_ti_documentation` |
| `0x92E2` | Permanent Fail | VIMR | Threshold | `I2` | 2 B | 1.0 | mV | `500` | `0..5500` | `verified_from_ti_documentation` |
| `0x92E4` | Permanent Fail | VIMR | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92E5` | Permanent Fail | VIMR | Relax Min Duration | `U2` | 2 B | 1.0 | s | `100` | `0..65535` | `verified_from_ti_documentation` |
| `0x92E7` | Permanent Fail | VIMA | Check Voltage | `I2` | 2 B | 1.0 | mV | `3700` | `0..5500` | `verified_from_ti_documentation` |
| `0x92E9` | Permanent Fail | VIMA | Min Active Current | `I2` | 2 B | 1.0 | mA | `50` | `0..32767` | `verified_from_ti_documentation` |
| `0x92EB` | Permanent Fail | VIMA | Threshold | `I2` | 2 B | 1.0 | mV | `200` | `0..5500` | `verified_from_ti_documentation` |
| `0x92ED` | Permanent Fail | VIMA | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92EE` | Permanent Fail | CFETF | OFF Threshold | `I2` | 2 B | 1.0 | mA | `5` | `0..32767` | `verified_from_ti_documentation` |
| `0x92F0` | Permanent Fail | CFETF | OFF Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92F1` | Permanent Fail | DFETF | OFF Threshold | `I2` | 2 B | 1.0 | mA | `-5` | `-32768..0` | `verified_from_ti_documentation` |
| `0x92F3` | Permanent Fail | DFETF | OFF Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92F4` | Permanent Fail | VSSF | Fail Threshold | `I2` | 2 B | 1.0 | counts | `100` | `0..32767` | `verified_from_ti_documentation` |
| `0x92F6` | Permanent Fail | VSSF | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92F7` | Permanent Fail | 2LVL | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92F8` | Permanent Fail | LFOF | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92F9` | Permanent Fail | HWMX | Delay | `U1` | 1 B | 1.0 | s | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x92FA` | Settings | Configuration | CFETOFF Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92FB` | Settings | Configuration | DFETOFF Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92FC` | Settings | Configuration | ALERT Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92FD` | Settings | Configuration | TS1 Config | `H1` | 1 B | 1.0 | bitfield | `0x7` | `0..255` | `verified_from_ti_documentation` |
| `0x92FE` | Settings | Configuration | TS2 Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x92FF` | Settings | Configuration | TS3 Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x9300` | Settings | Configuration | HDQ Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x9301` | Settings | Configuration | DCHG Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x9302` | Settings | Configuration | DDSG Pin Config | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..255` | `verified_from_ti_documentation` |
| `0x9303` | Settings | Configuration | DA Configuration | `H1` | 1 B | 1.0 | bitfield | `0x5` | `0..31` | `verified_from_ti_documentation` |
| `0x9304` | Settings | Configuration | Vcell Mode | `H2` | 2 B | 1.0 | bitfield | `0x0` | `0..65535` | `verified_from_ti_documentation` |
| `0x9307` | Settings | Configuration | CC3 Samples | `U1` | 1 B | 1.0 | samples | `80` | `1..255` | `verified_from_ti_documentation` |
| `0x9308` | Settings | FET | FET Options | `H1` | 1 B | 1.0 | bitfield | `0xd` | `0..63` | `verified_from_ti_documentation` |
| `0x9309` | Settings | FET | Chg Pump Control | `H1` | 1 B | 1.0 | bitfield | `0x1` | `0..7` | `verified_from_ti_documentation` |
| `0x930A` | Settings | FET | Precharge Start Voltage | `I2` | 2 B | 1.0 | mV | `0` | `0..5000` | `verified_from_ti_documentation` |
| `0x930C` | Settings | FET | Precharge Stop Voltage | `I2` | 2 B | 1.0 | mV | `0` | `0..5000` | `verified_from_ti_documentation` |
| `0x930E` | Settings | FET | Predischarge Timeout | `U1` | 1 B | 10.0 | ms (10ms LSB) | `5` | `0..255` | `verified_from_ti_documentation` |
| `0x930F` | Settings | FET | Predischarge Stop Delta | `U1` | 1 B | 10.0 | mV (10mV LSB) | `50` | `0..255` | `verified_from_ti_documentation` |
| `0x9310` | Settings | Current Thresholds | Dsg Current Threshold | `I2` | 2 B | 1.0 | mA | `100` | `0..32767` | `verified_from_ti_documentation` |
| `0x9312` | Settings | Current Thresholds | Chg Current Threshold | `I2` | 2 B | 1.0 | mA | `50` | `0..32767` | `verified_from_ti_documentation` |
| `0x9314` | Settings | Cell Open-Wire | Check Time | `U1` | 1 B | 1.0 | s | `0` | `0..255` | `verified_from_ti_documentation` |
| `0x9315` | Settings | Interconnect Resistances | Cell 1 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9317` | Settings | Interconnect Resistances | Cell 2 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9319` | Settings | Interconnect Resistances | Cell 3 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x931B` | Settings | Interconnect Resistances | Cell 4 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x931D` | Settings | Interconnect Resistances | Cell 5 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x931F` | Settings | Interconnect Resistances | Cell 6 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9321` | Settings | Interconnect Resistances | Cell 7 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9323` | Settings | Interconnect Resistances | Cell 8 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9325` | Settings | Interconnect Resistances | Cell 9 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9327` | Settings | Interconnect Resistances | Cell 10 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9329` | Settings | Interconnect Resistances | Cell 11 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x932B` | Settings | Interconnect Resistances | Cell 12 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x932D` | Settings | Interconnect Resistances | Cell 13 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x932F` | Settings | Interconnect Resistances | Cell 14 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9331` | Settings | Interconnect Resistances | Cell 15 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9333` | Settings | Interconnect Resistances | Cell 16 Interconnect | `I2` | 2 B | 1.0 | mOhm | `0` | `0..32767` | `verified_from_ti_documentation` |
| `0x9335` | Settings | Cell Balancing Config | Balancing Configuration | `H1` | 1 B | 1.0 | bitfield | `0x0` | `0..31` | `verified_from_ti_documentation` |
| `0x9336` | Settings | Cell Balancing Config | Min Cell Temp | `I1` | 1 B | 1.0 | °C | `-20` | `-128..127` | `verified_from_ti_documentation` |
| `0x9337` | Settings | Cell Balancing Config | Max Cell Temp | `I1` | 1 B | 1.0 | °C | `60` | `-128..127` | `verified_from_ti_documentation` |
| `0x9338` | Settings | Cell Balancing Config | Max Internal Temp | `I1` | 1 B | 1.0 | °C | `70` | `-128..127` | `verified_from_ti_documentation` |
| `0x9339` | Settings | Cell Balancing Config | Cell Balance Interval | `U1` | 1 B | 1.0 | s | `20` | `1..255` | `verified_from_ti_documentation` |
| `0x933A` | Settings | Cell Balancing Config | Cell Balance Max Cells | `U1` | 1 B | 1.0 | cells | `1` | `0..16` | `verified_from_ti_documentation` |
| `0x933B` | Settings | Cell Balancing Config | Cell Balance Min Cell V (Charge) | `I2` | 2 B | 1.0 | mV | `3900` | `0..5000` | `verified_from_ti_documentation` |
| `0x933D` | Settings | Cell Balancing Config | Cell Balance Min Delta (Charge) | `U1` | 1 B | 1.0 | mV | `40` | `0..255` | `verified_from_ti_documentation` |
| `0x933E` | Settings | Cell Balancing Config | Cell Balance Stop Delta (Charge) | `U1` | 1 B | 1.0 | mV | `20` | `0..255` | `verified_from_ti_documentation` |
| `0x933F` | Settings | Cell Balancing Config | Cell Balance Min Cell V (Relax) | `I2` | 2 B | 1.0 | mV | `3900` | `0..5000` | `verified_from_ti_documentation` |
| `0x9341` | Settings | Cell Balancing Config | Cell Balance Min Delta (Relax) | `U1` | 1 B | 1.0 | mV | `40` | `0..255` | `verified_from_ti_documentation` |
| `0x9342` | Settings | Cell Balancing Config | Cell Balance Stop Delta (Relax) | `U1` | 1 B | 1.0 | mV | `20` | `0..255` | `verified_from_ti_documentation` |
| `0x9343` | Settings | Manufacturing | Mfg Status Init | `H2` | 2 B | 1.0 | bitfield | `0x0` | `0..208` | `verified_from_ti_documentation` |

## Internal / Unexposed `map.bcfgx` Regions (Do Not Edit Directly)
- `PinMap=0x45D1`, `PinMask=0x4611`, `IOPinMap=0x4619`, `IOPinMask=0x4622` (ROM `0x4000+`)
- `prev_fet_control=0x936E`, `host_fet_ctl=0x936F`, `prev_alarm_mask=0x9371`, `cudep_status=0x9373` (internal firmware state RAM)
