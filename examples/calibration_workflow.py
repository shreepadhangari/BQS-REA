"""Calibration preview & optional commit workflow matching bqSBB.dll math."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bms_backend.bms import CalibrationManager
from bms_backend.device import BQ76952
from bms_backend.transport import I2CTransport, MockI2CTransport


def main() -> int:
    parser = argparse.ArgumentParser(description="BQ76952 calibration workflow demo.")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--apply", action="store_true")
    args = parser.parse_args()

    transport = MockI2CTransport() if args.mock else I2CTransport(bus=1, address=0x08)
    device = BQ76952(transport, write_mode_enabled=args.apply)
    device.connect()
    try:
        cal = CalibrationManager(device, sample_count=3 if args.mock else 10, sample_interval_s=0.0 if args.mock else 0.1)
        cell_res = cal.calibrate_cells({1: 3655.0, 2: 3657.0}, apply=args.apply, confirm=args.apply)
        for item in cell_res:
            print(f"Cell Gain Preview: {item}")

        curr_res = cal.calibrate_current_gain(-1250.0, apply=args.apply, confirm=args.apply)
        for item in curr_res:
            print(f"Current Gain Preview: {item}")

        temp_res = cal.calibrate_temperature_offset("internal", 25.4, apply=args.apply, confirm=args.apply)
        print(f"Temp Offset Preview: {temp_res}")
    finally:
        device.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
