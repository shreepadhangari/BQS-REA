# BQ76952 Hardware Communication Protocol Specification

**Target Bus:** Native Linux I²C (`/dev/i2c-1` default via `smbus2.i2c_rdwr` — `i2c_msg.write`, `i2c_msg.read`)  
**Default Target Address:** `0x08` (7-bit; corresponds to TI `0x10` 8-bit write / `0x11` 8-bit read)

---

## 1. I²C Wire Framing Modes (`smbus2.i2c_rdwr`)

Unlike legacy `SMBus.read_word_data`, production transactions use raw Repeated-Start I²C messages (`smbus2.i2c_rdwr`) to guarantee exact framing in both Standard Mode and CRC Mode and support variable-length block reads up to 36 bytes (`0x3E..0x61`).

### 1.1 Standard I²C Mode (No CRC — Default Out-of-Box)
- **Write:** `i2c_rdwr(i2c_msg.write(addr7, [reg, d0, d1, ...]))`
  - Wire: `[S] [addr_w] [reg] [d0] [d1] ... [P]`
- **Read:** `i2c_rdwr(i2c_msg.write(addr7, [reg]), i2c_msg.read(addr7, count))`
  - Wire: `[S] [addr_w] [reg] [RS] [addr_r] [d0] ... [d_{n-1}] [P]`

### 1.2 I²C with CRC Mode (`Settings:Configuration:Comm Type` = `0x11` / `0x12`)
Verified byte-by-byte against `CMAPI.dll` (`0x1000A7F0`, `0x1000A8C0`), `bq80xrw.dll` LUT (`0x10ad0`), and TI `SLUUBY2B` / `SLUUC32`:
- **Algorithm:** CRC-8/SMBus — polynomial `0x07` ($x^8 + x^2 + x + 1$), initial value `0x00`, MSB-first, no bit reflection, no final XOR.
- **CRC Write Transaction:**
  - Payload sent: `[reg, d0, crc0, d1, crc1, ..., d_{n-1}, crc_{n-1}]`
  - `crc0 = crc8([addr_w, reg, d0])` where `addr_w = (addr7 << 1) & 0xFE`
  - For every subsequent byte `i >= 1`: `crc_i = crc8([d_i])` (CRC state resets to `0x00` per byte)
- **CRC Read Transaction (Repeated Start Mandatory):**
  - Host writes `[reg]`, Repeated-Starts read of `2 * n` bytes: `[d0, crc0, d1, crc1, ..., d_{n-1}, crc_{n-1}]`
  - `crc0_expected = crc8([addr_w, reg, addr_r, d0])` where `addr_r = addr_w | 0x01`
  - For every subsequent byte `i >= 1`: `crc_i_expected = crc8([d_i])`
  - If any received `crc_i != crc_i_expected`, raise `CRCMismatchError` (never silently drop or substitute fake values).

---

## 2. Subcommand & Data Memory MAC Protocol (`0x3E..0x61`)

Verified against `DataMemoryCache$DataMemoryBlock`, `bqSBB.dll!nMACWrBlkRdBlk_wCfg`, `ReadI2CHDQSPI_DMRegion`, `WriteI2CHDQSPI_DMRegion`, and `SLUUBY2B`:

| Register | Size | Direction | Purpose |
|---|---|---|---|
| `0x3E` | 1 B | R/W | MAC Command Low Byte (and Data Memory Address Low Byte) |
| `0x3F` | 1 B | R/W | MAC Command High Byte (and Data Memory Address High Byte) |
| `0x40..0x5F` | 32 B | R/W | Transfer Buffer (Little-Endian unless explicitly Big-Endian like `0x0002 FW_VERSION`) |
| `0x60` | 1 B | R/W | MAC Transfer Checksum: `(~((cmd_lo + cmd_hi + sum(data)) & 0xFF)) & 0xFF` |
| `0x61` | 1 B | R/W | MAC Total Transfer Length: `4 + payload_len` (2B cmd + payload + 1B checksum + 1B length) |

### 2.1 Action-Only Subcommand (No Payload / No Readback)
1. Write 2 bytes `[cmd_lo, cmd_hi]` to `0x3E` (`0x3E..0x3F`).
2. Apply command-specific settling delay (e.g. `500 ms` for `RESET`, `250 ms` for `SET_CFGUPDATE`, `1200 ms` for `EXIT_CFGUPDATE`, `2-10 ms` typical).

### 2.2 Read Subcommand (e.g. `0x0001..0x0009`, `0x0057`, `0x0071..0x0087`, `0x00A0`, `0xF081`)
1. Write `[cmd_lo, cmd_hi]` to `0x3E`.
2. Wait initial execution delay (`~2 ms`, longer for `0x00A0 OTP_WR_CHECK` / `0x00A1 OTP_WRITE` polling).
3. Poll `0x3E..0x3F` (2 bytes) or read full 36-byte block `0x3E..0x61`:
   - Ready criterion (**NOT** a fabricated ready bit): BQ76952 echoes `[cmd_lo, cmd_hi]` at `0x3E..0x3F` once execution completes (while busy, the device returns `0xFF, 0xFF` per TI SLUUBY2B / `ProgrammingView` bytecode). Also handle I²C clock-stretching/transient NACKs with bounded timeout.
   - Note for `0x00A0` / `0x00A1`: `ProgrammingView` polls `0x3E..0x3F` up to timeout waiting for echoed command bytes before reading result bytes `[0x40..0x42]`.
4. Read `length_byte` at `0x61` (and checksum at `0x60`, plus data buffer `0x40..0x5F` — single 36-byte read from `0x3E` retrieves `[cmd_lo, cmd_hi, buf[32], checksum, total_len]` atomically).
5. Validate:
   - `echo == [cmd_lo, cmd_hi]`
   - `4 <= total_len <= 36` (`payload_len = total_len - 4`)
   - `(~((cmd_lo + cmd_hi + sum(buf[:payload_len])) & 0xFF)) & 0xFF == checksum`
   - Failure raises `MACValidationError` / `MACChecksumError` / `MACTimeoutError`.

### 2.3 Write Subcommand with Data (e.g. `0x0035`, `0x0070`, `0x0083`, `0x0084`, `0x0097`, `0x0098`)
1. Write `[cmd_lo, cmd_hi] + payload` (where `len(payload) <= 32`) starting at `0x3E` (atomic block write if supported, or `[cmd_lo, cmd_hi]` to `0x3E` + payload to `0x40`). Note: BQ76952 updates MAC data upon writing `0x60` (checksum) and `0x61` (`4 + len(payload)`).
2. Best atomic write sequence per SLUUBY2B / `WriteI2CHDQSPI_DMRegion`:
   - Transaction 1: Write `[0x3E, cmd_lo, cmd_hi, *payload]`
   - Transaction 2: Write `[0x60, checksum, total_len]`
   - For multi-byte Data Memory block writes (up to 32 bytes), verify by reading back the written Data Memory block!

---

## 3. Operating Modes, `CONFIG_UPDATE`, Security & Watchdog Rules

### 3.1 Entering & Exiting `CONFIG_UPDATE`
Verified from `ProgrammingView` (`0x009A` + `0x0090` + `0x0092`) and TI SLUUBY2B:
1. Check `BatteryStatus()[SEC1:SEC0]` — Data Memory writes require **UNSEALED (`10`)** or **FULLACCESS (`01`)** (`00` = uninitialized, `11` = SEALED refuses DM writes/reads).
2. If device is in SLEEP or `A4` revision requires it: optionally issue `SLEEP_DISABLE` (`0x009A`) before entering config update (`ProgrammingView` explicitly sends `0x009A` before `0x0090`).
3. Write `SET_CFGUPDATE` (`0x0090`) to `0x3E..0x3F`.
4. Poll `BatteryStatus()` (`0x12`) until bit 0 (`CFGUPDATE == 1`) within timeout (e.g., 500 ms).
5. Perform Data Memory writes (must use `try ... finally` to guarantee clean `EXIT_CFGUPDATE` when device remains reachable).
6. Write `EXIT_CFGUPDATE` (`0x0092`) to `0x3E..0x3F`, poll `BatteryStatus()` (`0x12`) until `CFGUPDATE == 0` (up to ~1200 ms). Note `EXIT_CFGUPDATE` clears `BatteryStatus()[POR]` and reloads `Alarm Enable()` from `Settings:Alarm:Default Alarm Mask`.

### 3.2 `0x00 Control Status` Quirk
Writing to `0x00` triggers legacy auto-detect behavior: the next read from `0x00` returns `0xFFA5` once before reverting to `Control Status()`. Only read `0x00`; never issue arbitrary writes to `0x00`.

### 3.3 Retry & Idempotency Rules
- **Idempotent reads** (Direct registers, read-only MAC subcommands, Data Memory reads): safe to retry on transient `OSError` / CRC mismatch up to configured retry limit with short backoff (`10-20 ms`).
- **State-mutating / Non-idempotent writes** (`RESET`, `SHUTDOWN`, `DEEPSLEEP`, `FUSE_TOGGLE`, `FET_ENABLE`, `PF_ENABLE`, `ALL_FETS_OFF/ON`, `OTP_WRITE`, `RESET_PASSQ`): **NEVER** blindly auto-retry on timeout/error without verifying whether the device received the command first! For example, `FUSE_TOGGLE` or `FET_ENABLE` toggles internal bits on each reception; `SWAP_COMM_MODE` changes the bus interface immediately so subsequent I²C messages at the old mode/address will NACK.
