"""Basic telemetry monitoring example supporting Raspberry Pi hardware or --mock."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bms_backend.bms import MonitoringService, TelemetryDataLogger
from bms_backend.device import BQ76952
from bms_backend.transport import I2CTransport, MockI2CTransport


def main() -> int:
    parser = argparse.ArgumentParser(description="Acquire live BQ76952 telemetry.")
    parser.add_argument("--bus", type=int, default=1)
    parser.add_argument("--addr", type=lambda x: int(x, 0), default=0x08)
    parser.add_argument("--crc", action="store_true")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--samples", type=int, default=3)
    parser.add_argument("--interval", type=float, default=0.5)
    parser.add_argument("--csv", type=str, default=None)
    args = parser.parse_args()

    transport = (
        MockI2CTransport(address=args.addr, crc_enabled=args.crc)
        if args.mock
        else I2CTransport(bus=args.bus, address=args.addr, crc_enabled=args.crc)
    )
    device = BQ76952(transport, write_mode_enabled=False)
    device.connect()
    try:
        monitor = MonitoringService(device)
        logger = TelemetryDataLogger(csv_path=args.csv) if args.csv else None
        for idx in range(args.samples):
            frame = monitor.poll_once(force_medium=True, force_slow=(idx == 0))
            if logger:
                logger.log_frame(frame)
            print(
                f"Sample {idx + 1}: Stack={frame.voltages.stack_v:.2f}V, "
                f"CC2={frame.current.cc2_ma:.1f}mA, "
                f"Power={frame.power.power_w:.2f}W, "
                f"IntTemp={frame.temperatures.internal_c:.2f}C"
            )
            if idx + 1 < args.samples:
                time.sleep(args.interval)
    finally:
        device.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
