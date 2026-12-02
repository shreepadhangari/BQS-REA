# Software Architecture — TI BQ76952 Python Backend

## 1. Layered Design

```
┌──────────────────────────────────────────────────────────────────────┐
│ Entry Points: cli.py  |  main.py (FastAPI + WebSocket /ws/telemetry) │
├──────────────────────────────────────────────────────────────────────┤
│ Application Services (bms_backend/bms/)                              │
│  MonitoringService · Voltage/Current/Power/Temperature/SOC           │
│  FETController · BalancingController · ProtectionMonitor             │
│  ConfigurationManager (.gg.csv) · CalibrationManager · DataLogger    │
├──────────────────────────────────────────────────────────────────────┤
│ Device Facade (bms_backend/device/bq76952.py)                        │
│  Write-mode gating · config_update() try/finally · DA User Units     │
│  Security transitions (UNSEAL/FULLACCESS/SEAL) · OTP safety checks   │
├──────────────────────────────────────────────────────────────────────┤
│ Protocol Engines (bms_backend/protocol/)                             │
│  CommandEngine (0x00..0x7F) · SubcommandEngine (MAC 0x3E..0x61)      │
│  DataMemoryEngine (0x9000..0x9FFF) · RegisterEngine (bitfields)      │
│  codecs.py (U1/U2/I1/I2/F4/H1/H2) · crc.py (0x07) · checksum.py      │
├──────────────────────────────────────────────────────────────────────┤
│ I2C Transport (bms_backend/transport/)                               │
│  BaseI2CTransport <- I2CTransport (/dev/i2c-* smbus2.i2c_rdwr + RLock│
│                   <- MockI2CTransport (stateful silicon simulator)   │
└──────────────────────────────────────────────────────────────────────┘
```

## 2. Concurrency & Event Loop Isolation

- `I2CTransport` guards every `open`, `read_register`, and `write_register` transaction under a single `threading.RLock()`. This guarantees multi-step MAC sequences (`0x3E..0x61`) never interleave across `MonitoringService` and FastAPI handlers.
- FastAPI REST routes execute blocking device methods via `starlette.concurrency.run_in_threadpool` (`run_bms_blocking`), keeping the asyncio event loop responsive.
- `MonitoringService` runs a dedicated daemon thread polling fast (`0.25 s`), medium (`1.0 s`), and slow (`5.0 s`) register groups and pushes serialized frames to `TelemetryBroadcaster` using `loop.call_soon_threadsafe` into bounded per-client queues (`maxsize=16`, dropping oldest stale frames if a WebSocket consumer stalls).

## 3. Specification-Driven Core

All direct register definitions (54 entries), MAC subcommands (78 entries), Data Memory parameters (272 entries), and bitfields (15 maps) load dynamically from [docs/bq76952_spec_map.json](file:///e:/Project/BMS/Major/BQS%20REA/docs/bq76952_spec_map.json) through [spec_loader.py](file:///e:/Project/BMS/Major/BQS%20REA/bms_backend/utilities/spec_loader.py). This prevents duplicate lookup tables across protocol engines, `.gg.csv` import/export, REST metadata endpoints, and CLI handlers.

## 4. Authentic Hardware Attribution vs. Derived Data

- Registers mapped directly to BQ76952 hardware (`Cell 1..16`, `Stack/PACK/LD`, `CC2`, temperatures, protections, FETs, balancing, Data Memory) come directly from verified chip transactions. If a bus transaction fails, the backend records explicit errors and `stale=True` rather than inventing `0` values.
- Measurements not exposed as direct BQ76952 registers (`PowerMonitor`, optional `SOCEstimator`) carry `source="APPLICATION_DERIVED"` and `hardware_supported=False`.
