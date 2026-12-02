# BQStudio Validation & Verification Report

## 1. Execution Environment Disclosure

- **Development & Test Host**: Windows (`win32`), Python `3.13.3`, `pytest 9.2.0`.
- **Physical Hardware Status**: **No physical TI BQ76952 EVM or Raspberry Pi 5 hardware I²C bus (`/dev/i2c-1`) is connected on this Windows host.** Accordingly, all runtime protocol execution in this session ran against `MockI2CTransport` (and fake `smbus2` injection stubs in `tests/test_transport.py`), while Linux hardware `/dev/i2c-*` access was validated for interface/framing correctness via code inspection and mocked `i2c_rdwr` testing.

## 2. Verification Matrix

| Capability | Static RE Verification | Mock / Automated Verification | On-Target Hardware Status |
|---|---|---|---|
| Baseline `i2c.py` compatibility (`0x08`, `/dev/i2c-1`, no CRC) | Verified directly from `i2c.py` (`SMBus(1)`, `0x08`, regs `0x14..0x7F`) | Tested via `examples/legacy_i2c_adapter.py --mock` | Pending Raspberry Pi + EVM |
| Repeated-Start `smbus2.i2c_rdwr` & idempotent retry rules | Verified against `CMAPI.dll` & Linux kernel `i2c_rdwr` contract | Tested via `_FakeSMBusMod` stub (`tests/test_transport.py`) | Pending Raspberry Pi + EVM |
| Wire CRC-8 (`0x07` poly, init `0x00`) | Decoded verbatim from `CMAPI.dll` (`0x1000A7F0`/`0x1000A8C0`) & `bq80xrw.dll` | Verified roundtrip + error injection (`tests/test_crc.py`, `test_transport.py`) | Pending Raspberry Pi + EVM (CRC enabled chip) |
| Direct registers `0x00..0x7F` & `0x00 -> 0xFFA5` quirk | Cross-checked `autogen.sbsx`, `commands.xml`, `tooltips.html`, `SLUUBY2B` | Verified (`tests/test_commands.py`, `tests/test_monitoring.py`) | Pending Raspberry Pi + EVM |
| MAC subcommand framing (`0x3E..0x61`, checksum, length, BE `FW_VERSION`) | Verified from `bqSBB.dll`, `commands.xml`, `SLUUBY2B` | Verified including busy poll & bad checksum (`tests/test_subcommands.py`) | Pending Raspberry Pi + EVM |
| Data Memory (`0x9180..0x9344`, `CONFIG_UPDATE`, readback verify) | Boundaries from `map.bcfgx`; types/bounds from `SLUUBY2B` (note `.bqz` `bcfg/*.bcfgx` encrypted) | Verified bounds, `try/finally` cleanup, mismatch catch (`tests/test_data_memory.py`) | Pending Raspberry Pi + EVM |
| `.gg.csv` import/export, diff & pre-write backup | Verified format from `WriteGGFile` & `ReadCSVFile` in `BQStudio` Java/C++ assets | Verified roundtrip against fixture (`tests/test_gg_csv.py`) | Pending Raspberry Pi + EVM |
| Multi-sample calibration (`10 × 100ms`, `2732` temp, `298261.6178` cap gain) | Disassembled verbatim from `bqSBB.dll` (`Calbq769x2`) | Verified all formulas & commit flow (`tests/test_calibration_and_safety.py`) | Pending Raspberry Pi + EVM |
| Protection/PF decoding, FET gating, OTP double-confirm lock | Bitfields verified against `autogen.sbsx` & `tooltips.html`; OTP from `0x00A0/0x00A1` | Verified all guards & error responses (`tests/test_calibration_and_safety.py`) | Pending Raspberry Pi + EVM (do NOT test OTP on disposable silicon unintentionally) |
| FastAPI REST + non-blocking `/ws/telemetry` + auth gating | Application architecture | Verified via ASGI HTTP + WebSocket tests (`tests/test_api.py`, `test_websocket.py`) | Ready to run on RPi |

## 3. Observed Automated Test Output

Running `pytest -v` executed **29 tests across 11 test modules** against stateful mocks and stubs:
- **Passed**: 29 / 29
- **Failed**: 0
- **Skipped**: 0

## 4. Recommended On-Target Raspberry Pi 5 Commissioning Checklist

Execute on the Raspberry Pi 5 with the BQ76952 EVM attached in **safe read-only mode first**:

1. `i2cdetect -y 1` -> verify `0x08` appears.
2. `python cli.py info --json` -> confirm `device_number_hex == "0x7695"`, expected `fw_version`, and `security_state`.
3. `python cli.py monitor --samples 5 --interval 0.5` -> compare Cell 1..16, Stack, PACK, and Internal/TS1 temperatures against original `i2c.py` baseline and handheld DMM.
4. `python cli.py export-gg baseline_evm.gg.csv` -> archive factory EVM Data Memory snapshot before any configuration edits.
5. Test `--allow-writes` dry-run `.gg.csv` diff and non-destructive FET off/on only on an isolated bench supply/load setup.
6. Only run `otp-check` when permanently validating final production OTP conditions (`otp-write` is irreversible!).
