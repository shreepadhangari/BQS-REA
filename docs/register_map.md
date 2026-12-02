# BQ76952 Complete Direct Register & MAC Subcommand Map

Derived from BQStudio `Monitor_7695_0_36-bq76952.bqz` (`autogen.sbsx`, `commands.xml`, `tooltips.html`) and TI `SLUUBY2B`.

## 1. Direct I²C Commands (8-bit Register Address)

| Addr | Name | Width | Type | Endian | Access | Scaling / Units | Notes |
|---|---|---|---|---|---|---|---|
| `0x00` | Control Status | 2 B | `H2` | little | R | 1.0 / bitfield | Writing 0x00 causes next read to return 0xFFA5 once; treat as read-only in normal operation. |
| `0x02` | Safety Alert A | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x03` | Safety Status A | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x04` | Safety Alert B | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x05` | Safety Status B | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x06` | Safety Alert C | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x07` | Safety Status C | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0A` | PF Alert A | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0B` | PF Status A | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0C` | PF Alert B | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0D` | PF Status B | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0E` | PF Alert C | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x0F` | PF Status C | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x10` | PF Alert D | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x11` | PF Status D | 1 B | `H1` | little | R | 1.0 / bitfield |  |
| `0x12` | Battery Status | 2 B | `H2` | little | R | 1.0 / bitfield |  |
| `0x14` | Cell 1 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x16` | Cell 2 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x18` | Cell 3 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x1A` | Cell 4 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x1C` | Cell 5 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x1E` | Cell 6 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x20` | Cell 7 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x22` | Cell 8 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x24` | Cell 9 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x26` | Cell 10 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x28` | Cell 11 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x2A` | Cell 12 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x2C` | Cell 13 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x2E` | Cell 14 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x30` | Cell 15 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x32` | Cell 16 Voltage | 2 B | `I2` | little | R | 1.0 / mV |  |
| `0x34` | Stack Voltage | 2 B | `I2` | little | R | configurable_userV (1mV or 10mV via DA_CONFIG[USER_VOLTS_CV]) / userV |  |
| `0x36` | PACK Pin Voltage | 2 B | `I2` | little | R | configurable_userV (1mV or 10mV via DA_CONFIG[USER_VOLTS_CV]) / userV |  |
| `0x38` | LD Pin Voltage | 2 B | `I2` | little | R | configurable_userV (1mV or 10mV via DA_CONFIG[USER_VOLTS_CV]) / userV |  |
| `0x3A` | CC2 Current | 2 B | `I2` | little | R | configurable_userA (0.1mA, 1mA, 10mA, 100mA via DA_CONFIG[USER_AMPS_1:0]) / userA |  |
| `0x3E` | MAC Command / Subcommand Low+High | 2 B | `H2` | little | R/W | 1.0 / hex |  |
| `0x40` | MAC Data Buffer (0x40-0x5F) | 32 B | `BYTES` | raw | R/W | 1.0 / bytes |  |
| `0x60` | MAC Transfer Checksum | 1 B | `U1` | little | R/W | 1.0 / hex |  |
| `0x61` | MAC Transfer Length | 1 B | `U1` | little | R/W | 1.0 / bytes |  |
| `0x62` | Alarm Status | 2 B | `H2` | little | R/W (write 1 to clear latched bits) | 1.0 / bitfield |  |
| `0x64` | Alarm Raw Status | 2 B | `H2` | little | R | 1.0 / bitfield |  |
| `0x66` | Alarm Enable | 2 B | `H2` | little | R/W | 1.0 / bitfield |  |
| `0x68` | Int Temperature | 2 B | `I2` | little | R | 0.1 K / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x6A` | CFETOFF Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x6C` | DFETOFF Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x6E` | ALERT Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x70` | TS1 Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x72` | TS2 Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x74` | TS3 Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x76` | HDQ Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x78` | DCHG Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x7A` | DDSG Temperature | 2 B | `I2` | little | R | 0.1 K (or mV if pin configured as ADCIN) / °C (0.1 K raw; or mV if ADCIN) | (x - 2732) / 10.0 (-273.2 K->C) |
| `0x7F` | FET Status | 1 B | `H1` | little | R | 1.0 / bitfield |  |

## 2. MAC Subcommands (`0x3E..0x61`)

| Subcommand | Name | Mode | Len | Endian | Sealed OK | Delay | Hazard | Description |
|---|---|---|---|---|---|---|---|---|
| `0x0001` | `DEVICE_NUMBER` | read | 2 B | little | True | 2 ms | No | Reports device part number (0x7695 for BQ76952) |
| `0x0002` | `FW_VERSION` | read | 6 B | big | True | 2 ms | No | [0..1] DevNum BE, [2..3] FW Ver BE (major.minor), [4..5] Build BCD BE |
| `0x0003` | `HW_VERSION` | read | 2 B | little | True | 2 ms | No | Device hardware revision |
| `0x0004` | `IROM_SIG` | read | 2 B | little | False | 10 ms | No | Instruction ROM signature |
| `0x0005` | `STATIC_CFG_SIG` | read | 2 B | little | False | 10 ms | No | Lower 15 bits static config signature; bit15 set on mismatch vs 0x91E0 |
| `0x0009` | `DROM_SIG` | read | 2 B | little | False | 10 ms | No | Data ROM signature |
| `0x000E` | `EXIT_DEEPSLEEP` | action | 0 B | - | True | 10 ms | No | Exits DEEPSLEEP mode |
| `0x000F` | `DEEPSLEEP` | action | 0 B | - | False | 10 ms | YES | Enters DEEPSLEEP mode (send twice per TRM / confirm explicitly) |
| `0x0010` | `SHUTDOWN` | action | 0 B | - | False | 10 ms | YES | Initiates SHUTDOWN sequence (requires explicit confirmation) |
| `0x0011` | `SLEEP` | action | 0 B | - | False | 10 ms | No | TI TRM Sleep / Hibernate request (not listed in v0.36 commands.xml UI; supported in SLUUBY2B) |
| `0x0012` | `RESET` | action | 0 B | - | False | 500 ms | YES | Full device reset; wipes volatile RAM config and toggles POR |
| `0x001C` | `PDSGTEST` | action | 0 B | - | False | 5 ms | YES | Toggles PDSG FET in FET Test mode (MfgStatus[FET_EN]=0) |
| `0x001D` | `FUSE_TOGGLE` | action | 0 B | - | False | 5 ms | YES | CRITICAL: Toggles FUSE pin drive; may blow physical chemical fuse! |
| `0x001E` | `PCHGTEST` | action | 0 B | - | False | 5 ms | YES | Toggles PCHG FET in FET Test mode (MfgStatus[FET_EN]=0) |
| `0x001F` | `CHGTEST` | action | 0 B | - | False | 5 ms | YES | Toggles CHG FET in FET Test mode (MfgStatus[FET_EN]=0) |
| `0x0020` | `DSGTEST` | action | 0 B | - | False | 5 ms | YES | Toggles DSG FET in FET Test mode (MfgStatus[FET_EN]=0) |
| `0x0022` | `FET_ENABLE` | action | 0 B | - | False | 5 ms | YES | Toggles MfgStatus[FET_EN] between FET Test mode (0) and autonomous firmware FET control (1) |
| `0x0024` | `PF_ENABLE` | action | 0 B | - | False | 5 ms | YES | Toggles MfgStatus[PF_EN] (Permanent Fail checking enable) |
| `0x0029` | `PF_RESET` | action | 0 B | - | False | 10 ms | YES | Clears active PF Status flags (Unsealed/FullAccess only) |
| `0x0030` | `SEAL` | action | 0 B | - | True | 10 ms | YES | Places device into SEALED security mode |
| `0x0035` | `SECURITY_KEYS` | read_write | 8 B | little | False | 10 ms | YES | Reads/writes 4x16-bit security keys (Unseal 1/2, FullAccess 1/2) |
| `0x0053` | `SAVED_PF_STATUS` | read | 5 B | little | False | 5 ms | No | OTP-saved PF Status A/B/C/D + Fuse Flag (0x72 after fuse blow) |
| `0x0057` | `MANUFACTURINGSTATUS` | read | 2 B | little | True | 2 ms | No | Reports Mfg Status flags (OTPW_EN, PF_EN, FET_EN, test flags) |
| `0x0070` | `MANU_DATA` | read_write | 32 B | raw | True | 5 ms | No | 32-byte Manufacturer Data scratchpad (write requires FULLACCESS) |
| `0x0071` | `DASTATUS1` | read | 32 B | little | True | 2 ms | No | Raw 32-bit voltage & simultaneous current counts for Cells 1-4 |
| `0x0072` | `DASTATUS2` | read | 32 B | little | True | 2 ms | No | Raw 32-bit voltage & simultaneous current counts for Cells 5-8 |
| `0x0073` | `DASTATUS3` | read | 32 B | little | True | 2 ms | No | Raw 32-bit voltage & simultaneous current counts for Cells 9-12 |
| `0x0074` | `DASTATUS4` | read | 32 B | little | True | 2 ms | No | Raw 32-bit voltage & simultaneous current counts for Cells 13-16 |
| `0x0075` | `DASTATUS5` | read | 32 B | little | True | 2 ms | No | VREG18, VSS, Max/MinCell, Vsum, Cell/FET/Max/Min/Avg Temps, CC3/CC1 Current, CC2/CC3 Counts |
| `0x0076` | `DASTATUS6` | read | 32 B | little | True | 2 ms | No | AccumCharge(i32 userAh), AccumChargeFraction(u32), AccumTime(u32 s), CFETOFF/DFETOFF/ALERT/TS1/TS2 Counts(i32) |
| `0x0077` | `DASTATUS7` | read | 16 B | little | True | 2 ms | No | TS3/HDQ/DCHG/DDSG 32-bit raw ADC counts |
| `0x0080` | `CUV_SNAPSHOT` | read | 32 B | little | True | 2 ms | No | 16 x i16 cell voltages captured just after last CUV fault |
| `0x0081` | `COV_SNAPSHOT` | read | 32 B | little | True | 2 ms | No | 16 x i16 cell voltages captured just after last COV fault |
| `0x0082` | `RESET_PASSQ` | action | 0 B | - | True | 2 ms | No | Resets accumulated charge (AccumCharge & AccumTime) |
| `0x0083` | `CB_ACTIVE_CELLS` | read_write | 2 B | little | True | 2 ms | YES | Read active cell balancing bitmask (bits 0-15); write mask to start manual balancing (0x0000 stops) |
| `0x0084` | `CB_SET_LVL` | read_write | 2 B | little | True | 2 ms | YES | Balances cells above specified threshold (mV, i16) |
| `0x0085` | `CBSTATUS1` | read | 2 B | little | True | 2 ms | No | Cell Balancing Present Time (u16 s) |
| `0x0086` | `CBSTATUS2` | read | 32 B | little | True | 2 ms | No | Cells 1-8 total cumulative balancing times (8 x u32 s) |
| `0x0087` | `CBSTATUS3` | read | 32 B | little | True | 2 ms | No | Cells 9-16 total cumulative balancing times (8 x u32 s) |
| `0x008A` | `PTO_RECOVER` | action | 0 B | - | True | 2 ms | No | Host recovery from Precharge Timeout (PTO) fault |
| `0x0090` | `SET_CFGUPDATE` | action | 0 B | - | False | 250 ms | YES | Enters CONFIG_UPDATE mode (halts FETs/measurements for safe Data Memory edits) |
| `0x0092` | `EXIT_CFGUPDATE` | action | 0 B | - | False | 1200 ms | No | Exits CONFIG_UPDATE mode, clears POR bit, reloads Alarm Enable, resumes operation |
| `0x0093` | `DSG_PDSG_OFF` | action | 0 B | - | True | 2 ms | YES | Turns off DSG and PDSG FETs via host control |
| `0x0094` | `CHG_PCHG_OFF` | action | 0 B | - | True | 2 ms | YES | Turns off CHG and PCHG FETs via host control |
| `0x0095` | `ALL_FETS_OFF` | action | 0 B | - | True | 2 ms | YES | Forces CHG, PCHG, DSG, and PDSG FETs OFF via host override |
| `0x0096` | `ALL_FETS_ON` | action | 0 B | - | True | 2 ms | YES | Clears host FET off overrides; allows FETs ON if no safety/PF/pin block exists |
| `0x0097` | `FET_CONTROL` | read_write | 1 B | little | True | 2 ms | YES | Read/write host FET disable bits (bit3=PDSG_OFF, bit2=DSG_OFF, bit1=PCHG_OFF, bit0=CHG_OFF when 1) |
| `0x0098` | `REG12_CONTROL` | read_write | 1 B | little | False | 2 ms | YES | Direct runtime control of REG1 and REG2 LDO voltage/enable outputs |
| `0x0099` | `SLEEP_ENABLE` | action | 0 B | - | True | 2 ms | No | Sets BatteryStatus[SLEEP_EN] allowing transition into SLEEP when criteria met |
| `0x009A` | `SLEEP_DISABLE` | action | 0 B | - | True | 2 ms | No | Clears BatteryStatus[SLEEP_EN] blocking SLEEP mode (used before CONFIG_UPDATE on A4 silicon) |
| `0x009B` | `OCDL_RECOVER` | action | 0 B | - | True | 2 ms | YES | Host recovery of Overcurrent in Discharge Latch |
| `0x009C` | `SCDL_RECOVER` | action | 0 B | - | True | 2 ms | YES | Host recovery of Short Circuit in Discharge Latch |
| `0x009D` | `LOAD_DETECT_RESTART` | action | 0 B | - | True | 2 ms | No | Restarts Load Detect after timeout |
| `0x009E` | `LOAD_DETECT_ON` | action | 0 B | - | True | 2 ms | No | Enables Load Detect current source on LD pin |
| `0x009F` | `LOAD_DETECT_OFF` | action | 0 B | - | True | 2 ms | No | Disables Load Detect current source on LD pin |
| `0x00A0` | `OTP_WR_CHECK` | read | 3 B | little | False | 50 ms | No | Checks OTP write readiness ([0]=status bitmask 0x80 OK, [1..2]=first failing addr if NODATA) |
| `0x00A1` | `OTP_WRITE` | read | 3 B | little | False | 200 ms | YES | IRREVERSIBLE: Burns RAM Data Memory to OTP memory (must verify OTP_WR_CHECK == 0x80 & FULLACCESS + CONFIG_UPDATE + double confirm) |
| `0x2800` | `CFETOFF_LO` | action | 0 B | - | False | 2 ms | No | Drives CFETOFF GPO pin LOW |
| `0x2801` | `CFETOFF_HI` | action | 0 B | - | False | 2 ms | No | Drives CFETOFF GPO pin HIGH |
| `0x2802` | `DFETOFF_LO` | action | 0 B | - | False | 2 ms | No | Drives DFETOFF GPO pin LOW |
| `0x2803` | `DFETOFF_HI` | action | 0 B | - | False | 2 ms | No | Drives DFETOFF GPO pin HIGH |
| `0x2806` | `ALERT_LO` | action | 0 B | - | False | 2 ms | No | Drives ALERT GPO pin LOW |
| `0x2807` | `ALERT_HI` | action | 0 B | - | False | 2 ms | No | Drives ALERT GPO pin HIGH |
| `0x2808` | `HDQ_LO` | action | 0 B | - | False | 2 ms | No | Drives HDQ GPO pin LOW |
| `0x2809` | `HDQ_HI` | action | 0 B | - | False | 2 ms | No | Drives HDQ GPO pin HIGH |
| `0x2810` | `DCHG_LO` | action | 0 B | - | False | 2 ms | No | Drives DCHG GPO pin LOW |
| `0x2811` | `DCHG_HI` | action | 0 B | - | False | 2 ms | No | Drives DCHG GPO pin HIGH |
| `0x2818` | `DDSG_LO` | action | 0 B | - | False | 2 ms | No | Drives DDSG GPO pin LOW |
| `0x2819` | `DDSG_HI` | action | 0 B | - | False | 2 ms | No | Drives DDSG GPO pin HIGH |
| `0x2857` | `PF_FORCE_A` | action | 0 B | - | False | 5 ms | YES | Forces Commanded Permanent Fail (CMDF) stage A |
| `0x29A3` | `PF_FORCE_B` | action | 0 B | - | False | 5 ms | YES | Completes Commanded Permanent Fail (CMDF) trigger after PF_FORCE_A |
| `0x29BC` | `SWAP_COMM_MODE` | action | 0 B | - | False | 10 ms | YES | Switches comm mode to Settings:Configuration:Comm Type / I2C Address (breaks current I2C session if address/mode changes!) |
| `0x29E7` | `SWAP_TO_I2C` | action | 0 B | - | False | 10 ms | YES | Immediately switches interface to I2C |
| `0x7C35` | `SWAP_TO_SPI` | action | 0 B | - | False | 10 ms | YES | Immediately switches interface to SPI (will drop I2C communication!) |
| `0x7C40` | `SWAP_TO_HDQ` | action | 0 B | - | False | 10 ms | YES | Immediately switches interface to HDQ (will drop I2C communication!) |
| `0xF081` | `READ_CAL1` | read | 12 B | little | False | 2 ms | No | Reads calibration sample counter [0..1], CC2 raw counts [2..5] i32, PACK counts [6..7] i16, TOS counts [8..9] i16, LD counts [10..11] i16 |
| `0xF090` | `CAL_CUV` | read_write | 2 B | little | False | 10 ms | YES | Calibrates CUV comparator trim using top cell input (CONFIG_UPDATE mode only) |
| `0xF091` | `CAL_COV` | read_write | 2 B | little | False | 10 ms | YES | Calibrates COV comparator trim using top cell input (CONFIG_UPDATE mode only) |

## 3. Bitfield Reference

### `0x00_ControlStatus`
- **Bit 2:** DEEPSLEEP
- **Bit 1:** LD_TIMEOUT
- **Bit 0:** LD_ON
### `0x02_0x03_SafetyA`
- **Bit 7:** SCD
- **Bit 6:** OCD2
- **Bit 5:** OCD1
- **Bit 4:** OCC
- **Bit 3:** COV
- **Bit 2:** CUV
### `0x04_0x05_SafetyB`
- **Bit 7:** OTF
- **Bit 6:** OTINT
- **Bit 5:** OTD
- **Bit 4:** OTC
- **Bit 2:** UTINT
- **Bit 1:** UTD
- **Bit 0:** UTC
### `0x06_SafetyAlertC`
- **Bit 7:** OCD3
- **Bit 6:** SCDL
- **Bit 5:** OCDL
- **Bit 4:** COVL
- **Bit 3:** PTOS
### `0x07_SafetyStatusC`
- **Bit 7:** OCD3
- **Bit 6:** SCDL
- **Bit 5:** OCDL
- **Bit 4:** COVL
- **Bit 2:** PTO
- **Bit 1:** HWDF
### `0x0A_0x0B_PFA`
- **Bit 7:** CUDEP
- **Bit 6:** SOTF
- **Bit 4:** SOT
- **Bit 3:** SOCD
- **Bit 2:** SOCC
- **Bit 1:** SOV
- **Bit 0:** SUV
### `0x0C_0x0D_PFB`
- **Bit 7:** SCDL
- **Bit 4:** VIMA
- **Bit 3:** VIMR
- **Bit 2:** 2LVL
- **Bit 1:** DFETF
- **Bit 0:** CFETF
### `0x0E_PFAlertC`
- **Bit 6:** HWMX
- **Bit 5:** VSSF
- **Bit 4:** VREF
- **Bit 3:** LFOF
### `0x0F_PFStatusC`
- **Bit 7:** CMDF
- **Bit 6:** HWMX
- **Bit 5:** VSSF
- **Bit 4:** VREF
- **Bit 3:** LFOF
- **Bit 2:** IRMF
- **Bit 1:** DRMF
- **Bit 0:** OTPF
### `0x10_0x11_PFD`
- **Bit 0:** TOSF
### `0x12_BatteryStatus`
- **Bit 15:** SLEEP
- **Bit 13:** SD_CMD
- **Bit 12:** PF
- **Bit 11:** SS
- **Bit 10:** FUSE
- **Bit 9:8:** {'name': 'SEC1:SEC0', 'values': {'0': 'UNINITIALIZED', '1': 'FULLACCESS', '2': 'UNSEALED', '3': 'SEALED'}}
- **Bit 7:** OTPB
- **Bit 6:** OTPW
- **Bit 5:** COW_CHK
- **Bit 4:** WD
- **Bit 3:** POR
- **Bit 2:** SLEEP_EN
- **Bit 1:** PCHG_MODE
- **Bit 0:** CFGUPDATE
### `0x62_0x64_0x66_Alarm`
- **Bit 15:** SSBC
- **Bit 14:** SSA
- **Bit 13:** PF
- **Bit 12:** MSK_SFALERT
- **Bit 11:** MSK_PFALERT
- **Bit 10:** INITSTART
- **Bit 9:** INITCOMP
- **Bit 7:** FULLSCAN
- **Bit 6:** XCHG
- **Bit 5:** XDSG
- **Bit 4:** SHUTV
- **Bit 3:** FUSE
- **Bit 2:** CB
- **Bit 1:** ADSCAN
- **Bit 0:** WAKE
### `0x7F_FETStatus`
- **Bit 6:** ALRT_PIN
- **Bit 5:** DDSG_PIN
- **Bit 4:** DCHG_PIN
- **Bit 3:** PDSG_FET
- **Bit 2:** DSG_FET
- **Bit 1:** PCHG_FET
- **Bit 0:** CHG_FET
### `0x0057_ManufacturingStatus`
- **Bit 7:** OTPW_EN
- **Bit 6:** PF_EN
- **Bit 5:** PDSG_TEST
- **Bit 4:** FET_EN
- **Bit 2:** DSG_TEST
- **Bit 1:** CHG_TEST
- **Bit 0:** PCHG_TEST
### `0x00A0_0x00A1_OTPResult`
- **Bit 7:** OK
- **Bit 5:** LOCK
- **Bit 4:** NOSIG
- **Bit 3:** NODATA
- **Bit 2:** HT
- **Bit 1:** LV
- **Bit 0:** HV
