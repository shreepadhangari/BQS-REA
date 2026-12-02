# TI BQ76952 Python BMS Backend (BQStudio-Equivalent for Raspberry Pi 5)

A native **Python 3.11+** Linux ARM64 (`aarch64`) backend replicating **Texas Instruments BQStudio** monitoring, control, configuration (`.gg.csv`), Data Memory management, diagnostics, calibration, and rotating telemetry logging for the **TI BQ76952** battery monitor and protector IC over Raspberry Pi hardware `/dev/i2c-*`.

Zero runtime dependency on Windows, BQStudio, EV2400 USB HID drivers, DLLs, or Wine.

## Preserved Repository Assets

- [i2c.py](<file:///e:/Project/BMS/Major/BQS%20REA/i2c.py>): Original working Raspberry Pi reference script (`SMBus(1)`, `0x08` 7-bit I²C without CRC) — preserved untouched. Use [examples/legacy_i2c_adapter.py](<file:///e:/Project/BMS/Major/BQS%20REA/examples/legacy_i2c_adapter.py>) as an adapter built on the new backend.
- `BQ Studio/`: Proprietary TI installation examined via static reverse engineering only; untouched and never packaged at runtime.

## Project Structure

- `bms_backend/transport/`: Abstract I²C interface, Linux `smbus2.i2c_rdwr` Repeated-Start driver ([i2c_transport.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/transport/i2c_transport.py>)), stateful simulator ([mock_transport.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/transport/mock_transport.py>)).
- `bms_backend/protocol/`: Wire CRC-8 `0x07` framing ([crc.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/crc.py>)), MAC `0x3E..0x61` checksum engine ([checksum.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/checksum.py>), [subcommand_engine.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/subcommand_engine.py>)), direct commands ([command_engine.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/command_engine.py>)), bitfield decoder ([register_engine.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/register_engine.py>)), Data Memory engine ([data_memory_engine.py](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/protocol/data_memory_engine.py>)).
- `bms_backend/device/`: [BQ76952](<file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/device/bq76952.py>) unified driver with `READ_ONLY_MODE` gating, `CONFIG_UPDATE` context manager (`try`/`finally`), security state transitions, and OTP safety checks.
- `bms_backend/bms/`: Voltage, Current, Power (application-derived), Temperature (with ADCIN awareness), optional SOC Estimator (application-derived), FET control, Cell Balancing, Protection monitoring, Diagnostics, Data Memory, `.gg.csv` Configuration, Multi-sample Calibration, Monitoring Service, and Telemetry Data Logger.
- `bms_backend/api/`: FastAPI REST endpoints and non-blocking WebSocket broadcaster (`/ws/telemetry`) bound to `127.0.0.1` by default with token auth on mutating endpoints.
- `cli.py` & `main.py`: Production CLI (`bq76952-cli`) and ASGI server entrypoint.
- `docs/`: Reverse engineering report, wire protocol specification, machine-readable JSON spec ([bq76952_spec_map.json](<file:///e:/Project/BMS/Major/BQS%20REA/docs/bq76952_spec_map.json>)), architecture guide, Raspberry Pi setup, and validation report.

## Quickstart

### On Raspberry Pi 5 (Real Hardware `/dev/i2c-1` @ `0x08`)

```bash
chmod +x install_raspberry_pi.sh
./install_raspberry_pi.sh
source .venv/bin/activate

# Read device identity and full decoded state (safe read-only mode)
python cli.py info --json

# Stream telemetry & write rotating CSV/JSONL logs
python cli.py monitor --samples 10 --interval 0.5 --log-csv logs/pack.csv

# Export RAM Data Memory to BQStudio .gg.csv format
python cli.py export-gg my_pack.gg.csv

# Start REST + WebSocket server (bound to 127.0.0.1:8000)
BMS_API_TOKEN="change-me" python main.py
```

### Offline / Simulation Mode (`--mock`)

Hardware failure never silently falls back to simulation; use `--mock` explicitly for offline development:

```bash
python cli.py --mock info --json
python cli.py --mock --crc monitor --samples 3
python cli.py --mock --allow-writes write-dm "Protections:COV:Threshold" 82 --dry-run
pytest -v
```

## Safety Model

1. **Read-Only Default**: Backend starts with `write_mode_enabled=False`; Data Memory writes, FET toggles, balancing commands, and power mode transitions raise `SafetyLockError` unless explicitly unlocked.
2. **Idempotency & Retries**: Read transactions use `smbus2.i2c_rdwr` Repeated Start and retry only idempotent reads. Non-idempotent writes (`FET_ENABLE`, `FUSE_TOGGLE`, `RESET`, `SHUTDOWN`, `OTP_WRITE`) never blindly retry.
3. **Atomic `CONFIG_UPDATE` & Verify**: Every Data Memory modification runs inside `device.config_update()` (`0x009A SLEEP_DISABLE` check + `0x0090 SET_CFGUPDATE` -> write -> readback verify -> `0x0092 EXIT_CFGUPDATE` in `finally`). `.gg.csv` imports save an automatic pre-write backup snapshot first.
4. **Irreversible OTP Gate**: `0x00A1 OTP_WRITE` requires `write_mode_enabled=True`, `FULLACCESS`, active `CONFIG_UPDATE`, passing `0x00A0 OTP_WR_CHECK` (`OK` bit 7 set), plus both `confirm_hazardous=True` and `confirm_irreversible_otp=True`.
