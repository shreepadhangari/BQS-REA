# Reverse Engineering Report: TI BQStudio (`1.3.128`) & Existing `i2c.py` Baseline

**Target IC:** Texas Instruments BQ76952 (3-Series to 16-Series Battery Monitor and Protector)  
**Target Host Platform:** Raspberry Pi 5, Raspberry Pi OS (Bookworm/Trixie, Linux ARM64 / `aarch64`), Python 3.11+, native `/dev/i2c-*` (`smbus2`)  
**Policy Compliance:** Static extraction & bytecode/disassembly inspection only (`rea` + Python binary/PE/ZIP inspection + MSVC `dumpbin`). Proprietary BQStudio assets remain quarantined outside the project repository and are neither modified nor redistributed.

---

## 1. Baseline Inspection of Existing `i2c.py`

Analysis of [`i2c.py`](file:///e:/Project/BMS/Major/BQS%20REA/i2c.py) established the reference hardware configuration and baseline telemetry behavior:

| Parameter | Observed in `i2c.py` | Protocol Classification & Assessment |
|---|---|---|
| I²C Bus | `SMBus(1)` (`/dev/i2c-1`) | Hardware Linux I²C bus `1` |
| 7-bit I²C Address | `0x08` (`BQ76952_ADDR = 0x08`) | Matches BQStudio `I2C_TargetAddr=0x10` (TI 8-bit write address `0x10 >> 1 = 0x08`) |
| Framing Mode | `smbus2.SMBus`: `read_word_data`, `read_byte_data` | Standard I²C (no CRC byte stream); limited to single direct 1/2-byte registers |
| CRC Status | Disabled (`0x07` CRC not handled) | Target BQ76952 EVM runs default standard I²C (`0x07` / `0x08` Comm Type) |
| Direct Reads Implemented | Cells 1–16 (`0x14..0x32` signed `s16` mV), Stack (`0x34` `u16 * 0.01 V`), Pack (`0x36` `u16 * 0.01 V`), CC2 (`0x3A` `s16` mA), Alarm Status (`0x62` `u16`), Int Temp (`0x68`), TS1 Temp (`0x70`), FET Status (`0x7F` `u8`) | Verified accurate for standard `userV = cV` (`10 mV`) and `userA = mA` (`1 mA`) defaults |
| Temperature Scaling | `raw * 0.1 - 273.15` | Slight 0.05 °C difference vs BQStudio's `(raw - 2732) / 10` (`-273.20 °C`) |
| Delay Behavior | `time.sleep(0.001)` between cell reads; `SAMPLE_INTERVAL_SEC = 1.0` | Functional single-threaded poll; `0x00` MAC / DM writes not implemented |
| Error Handling | Catches `OSError` and logs warning; skips failed row | Tolerant of transient NACK/I²C errors; lacks grouped fault diagnostics |
| Output | Appends to `bq76952_telemetry.csv` | Simple CSV logging without metadata header or rotation |

**Gap Summary vs Full BQStudio Scope:** `i2c.py` does not implement I²C CRC mode, Repeated-Start raw `i2c_rdwr` multi-byte block transfers, MAC (`0x3E..0x61`) read/write/checksum verification, Data Memory editing (`CONFIG_UPDATE`), `.gg.csv` import/export, Safety/PF full bitfield decoding, FET test/control commands, Cell Balancing monitoring/control, calibration workflows, or OTP diagnostics.

---

## 2. BQStudio Static Extraction & Tooling Audit

### 2.1 Installer Unpacking (Static Analysis Only)
- **Source Installer:** `BQ Studio/BatteryManagementStudio-1.3.128_Build1a-windows-installer.exe` (`214,987,104` bytes, SHA-256: `11ee9c...b8`).
- **PE Inspection (`rea`):** DigiCert / Texas Instruments Authenticode signature verified via `rea:inspect_pe_certificates`; BitRock/Tk installer GUI resources identified via `rea:inspect_pe_resources`; high-entropy payload starting around `0x2D0000` via `rea:inspect_byte_entropy`.
- **Static Unpacker Findings:** BitRock InstallBuilder (`19.12.0`), CookFS v2 (`CFS0002`, 10 LZMA-alone pages + Deflate `CFS2.200` tree at `0x0c9e32c1`) + Tclkit Metakit VFS (`0x0c9e6360`). A pure-Python extractor unpacked 206 relevant files (excluding bundled JRE & VC++ redistributable) to temporary scratch space without executing the installer.

### 2.2 Device Bundles (`.bqz`) & Encryption Limitation
Three BQ76952 device bundles were inspected in `Artifacts/config/`:
- `Monitor_7695_0_24-bq76952.bqz` (`108,223` bytes)
- `Monitor_7695_0_28-bq76952.bqz` (`108,846` bytes)
- `Monitor_7695_0_36-bq76952.bqz` (`114,565` bytes, SHA-256: `c87263...11`) — **primary v0.36 build 39 reference**

Using `rea:open_binary` + `rea:inspect_artifact` + `rea:extract_artifact`:
- **Unencrypted XML/HTML Assets Extracted:**
  1. `targetinfo.xml`: Confirms `DeviceName=bq76952`, `DeviceIdentifier=bq76952 v0.36 build 39`, `BaseHardware=bq769x2`, `I2C_TargetAddr=0x10` (8-bit write addr = `0x08` 7-bit), `MemoryAccessMethod=I2CFWSDKMode`, `ConfigUpdate=True`, `Max2SiRevision=A4`.
  2. `bcfg/main.bcfgx` & `bcfg/map.bcfgx`: Reveals exact hardware platform (`7692`), firmware (`0.36` b39), and exact Data Memory block base addresses (`0x9180..0x9373` + ROM/OTP map).
  3. `toolcustomization/commands.xml`: All 39 MAC subcommands with `writestyle`, byte endianness, offsets, lengths, sealed access permissions, and delays (e.g., `RESET` `0x0012` 500 ms).
  4. `toolcustomization/ui.xml` & `plugins.xml`: Memory spaces (`DataROM 0x4000` len `0x1a8`, `ConfigRAM 0x9180` len `0x1a8`, `OTP 0xc000` len `0x1a8`, `OTPXOR 0xc3a0` len `0x1a8`), Dashboard defaults (`Stack voltage`, `TS1 Temperature`, `CC2 Current`), active plugins.
  5. `sbs/autogen.sbsx`: Complete 143 SBS register + MAC data block mappings (all 50 direct registers + 93 MAC-backed fields including `DASTATUS1..7`, `SAVED_PF_STATUS`, `MANUFACTURINGSTATUS`, `CUV/COV_SNAPSHOT`, `CB_ACTIVE_CELLS`, `CBSTATUS1..3`) with bitfields, formats, formulas (`x - 2732`), and units.
  6. `doc/tooltips.html`: 785 structured HTML sections describing every Data Memory parameter, bitfield, direct register, and subcommand tooltip.

- **Documented Tooling & Container Limitation:**
  - **11 of 19 files inside `Monitor_7695_0_36-bq76952.bqz` (`bcfg/*.bcfgx`) are ZIP-encrypted** (`flag_bits & 0x1`). `rea:extract_artifact` explicitly refuses encrypted entries per platform policy, and cracking/bypassing encryption is out of bounds.
  - **Resolution:** Every parameter name, hierarchy, description, bitfield, and subclass boundary address (`map.bcfgx`) was obtained from the unencrypted BQStudio assets (`tooltips.html`, `map.bcfgx`, `autogen.sbsx`, `commands.xml`, DLL/JAR code). Individual parameter exact hex addresses, data types (`U1/U2/U4/I1/I2/I4/F4/H1/H2`), scaling, defaults, and min/max bounds were cross-verified against official TI documentation (**BQ76952 Technical Reference Manual `SLUUBY2B`**, **Calibration & OTP Guide `SLUAA32`**, **`BQ769x2Header.h` / `SLUC701`**, **`SLUUC32`**) and mathematically checked for byte-contiguity against `map.bcfgx` block boundaries. Every parameter carries an explicit verification tag in `bq76952_spec_map.json`.

---

## 3. Native DLL & Java Plugin Findings

### 3.1 Native Communication Libraries (`CMAPI.dll`, `bq80xrw.dll`, `bqSBB.dll`)
- **`bq80xrw.dll`:** Exported I²C/SMBus primitives and 256-entry CRC-8 lookup table at file offset `0x10ad0` (`00 07 0e 09 1c 1b 12 15 ...`), proving standard **CRC-8/SMBus (`0x07`, init `0x00`, MSB-first, no final XOR)**.
- **`CMAPI.dll` (`SDKI2CCRCWriteBlock` @ `0x10004510` -> `0x1000A7F0`, `SDKI2CCRCReadBlock` @ `0x100042b0` -> `0x1000A8C0`):**
  Disassembly revealed exact I²C CRC byte coverage:
  - **Write:** First byte (`data[0]`) CRC covers `[addr_w, reg, data[0]]`; subsequent bytes (`data[1..N-1]`) reset CRC state (`0x00`) and cover `[data[i]]` alone.
  - **Read (Repeated Start):** First byte (`data[0]`) CRC covers `[addr_w, reg, addr_r, data[0]]` (`4 bytes`, `addr_r = addr_w | 1`); subsequent bytes (`data[1..N-1]`) reset CRC state (`0x00`) and cover `[data[i]]` alone.
- **`bqSBB.dll`:**
  - `nMACWrBlkRdBlk_wCfg` (`0x10024430`), `ReadI2CHDQSPI_DMRegion` (`0x10023090`), `WriteI2CHDQSPI_DMRegion` (`0x10023e90`): Uses checksum `(~sum_bytes) & 0xFF` (`0x10024730`) over `[cmd_lo, cmd_hi, payload...]` (or Data Memory address + payload), writes/reads `0x3E..0x61`, and verifies echoed `[cmd_lo, cmd_hi]` in readback (`buf[0..1]`). Includes retry/sleep delays on busy/incomplete readback.
  - `Calbq769x2` (`0x10015f90` & helpers `0x10012550`, `0x10012830`, `0x10012db0`, `0x10013d40`, `0x10013d90`, `0x10014770`, `0x10016670`): Revealed exact calibration formulas:
    - Samples 10 consecutive readings at **100 ms intervals** (`Sleep(100)`) from `DASTATUS1..4` (`0x0071..0x0074`) and `READ_CAL1` (`0xF081`).
    - Divides 32-bit raw cell counts (`DASTATUS1..4`) and 32-bit raw `CC2 Counts` (`READ_CAL1[2..5]`) by **256** (`idiv 0x100` / signed `sar 8`), whereas `PACK`, `TOS`, `LD` counts (`READ_CAL1[6..11]`) are signed 16-bit averages.
    - Cell Gain: `int((target_mV + Vcell_Offset) / avg_cell_counts_div256 * 65536)` (`I2`).
    - Pack / TOS / LD Gain: `int((target_userV + Vdiv_Offset) / avg_div_counts * 65536)` (`U2`).
    - CC Gain (`F4`): `float(target_mA) / (avg_cc2_div256 - Board_Offset / CC_Offset_Samples)` (requires `|avg_cc2_div256 - offset| > 5.0` counts when `|target_mA| >= 100 mA`), and `Capacity Gain = CC Gain * 298261.6178`.
    - Temperature Offsets (`I1`, `0.1 °C`): `new_offset = old_offset + (int(target_C * 10) - (raw_0p1K - 2732))`.
  - `WriteGGFile` (`0x1000ed20`) / `WritePublicGGFile` (`0x100102c0`): Confirmed `.gg.csv` comment header (`* File created ...`, `* Device Number`, `* Firmware Version`, etc.) and CSV column layout (`Class, Subclass, Name, Value, Unit`).

### 3.2 Eclipse / Java Plugin Bytecode (`com.ti.evswsdk.*`)
- **`DataMemoryCache$DataMemoryBlock`:** Confirmed 36-byte MAC block read at `0x3E` (`[cmd_lo, cmd_hi, 32B data, checksum@0x60, len@0x61]`) and checksum rule `(~(sum & 0xFF)) & 0xFF`.
- **`ReadCSVFile` & `DFView` (`$8`, `$20`, `$43`):** Confirmed `*` comment-line skipping, 5-column `.gg.csv` parsing, automatic `CONFIG_UPDATE` job scheduling on parameter writes (`WriteParameter` followed by `ReadParameter` verification), and `Sleep/CfgUpdate` sequencing.
- **`ProgrammingView` (`programming769x2`):**
  - Confirmed `A4` silicon revision pre-step: writes `0x009A` (`SLEEP_DISABLE`, `1000 ms` delay) before `0x0090` (`SET_CFGUPDATE`, `250 ms` delay), and exits via `0x0092` (`EXIT_CFGUPDATE`, `1200 ms` delay).
  - Confirmed `0x00A0` (`OTP_WR_CHECK`) & `0x00A1` (`OTP_WRITE`) status bit decoding (`0x80 = OK`, `0x20 = LOCK`, `0x10 = NOSIG`, `0x08 = NODATA + fail addr [1..2] LE`, `0x04 = HT`, `0x02 = LV`, `0x01 = HV`) and strict requirement of `FULLACCESS` + `CONFIG_UPDATE` + user confirmation before burning OTP.
- **`SbsItem` & `SbsIntervalLogger`:** Confirmed register/MAC polling Styles, `x - 2732` temperature formula (`0.1 K` to `0.1 °C`), bitfield suppression of `RSVD` columns, and separate telemetry + error log generation.

---

## 4. Separation: IC Hardware vs Application-Side Functionality

| Domain | Executed On BQ76952 IC Hardware | Implemented On Host Application Side (BQStudio / Python Backend) |
|---|---|---|
| Telemetry ADC Scanning | Cell 1–16, Stack/PACK/LD, CC1/CC2/CC3, Temp sensors, Passed Charge | Multi-group polling scheduler, stale-data flags, power computation (`V * I`), unit formatting (`V`, `mV`, `A`, `°C`, `W`) |
| Protections & PF | Primary HW comparators (COV/CUV/OCC/OCD1/OCD2/SCD), FW timers (OTC/OTD/OTF/UT/OCD3/HWD/PTO), PF triggers & fuse drive | Bitfield decoding, severity/latch/recovery classification, alert history & audit logging |
| FET Control | Autonomous protection FET off/recovery, body-diode protection, hardware pins (`CFETOFF`/`DFETOFF`), `ALL_FETS_OFF/ON`, `FET_CONTROL`, `FET_ENABLE`, `PCHGTEST/CHGTEST/DSGTEST/PDSGTEST` | Safety confirmation gates, mode checks, test-mode orchestration |
| Cell Balancing | Autonomous timer/delta/temp-gated balancing, `CB_ACTIVE_CELLS` (manual override), `CB_SET_LVL`, `CBSTATUS1..3` | Duty visualization, manual cell balance safety gating, balancing session metrics |
| Configuration & Calibration | Volatile Config RAM (`0x9180..0x9344`), `SET/EXIT_CFGUPDATE`, `READ_CAL1`, `DASTATUS1..4`, `CAL_CUV/COV`, OTP burn | Multi-sample averaging (`10 × 100 ms`), gain/offset math, pre-write backup, `.gg.csv` import/export, diff & validation |
| State-of-Charge / Health | Coulomb counting (`DASTATUS6`: AccumCharge + Fraction + Time) ONLY; **NO on-chip gauge (SoC/SoH)** | Optional coulomb-counting/OCV SoC/SOH host estimator clearly labeled `APPLICATION_DERIVED` |
| Data Logging | None | Asynchronous buffered CSV / JSONL interval logging, rotation, communication error logging |
