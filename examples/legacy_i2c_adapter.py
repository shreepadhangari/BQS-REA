"""Backward-compatible adapter matching the original i2c.py telemetry snapshot shape.

Original i2c.py is preserved untouched in the repository root. This adapter uses
the new production backend over the same default /dev/i2c-1 0x08 parameters.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bms_backend.bms import MonitoringService
from bms_backend.device import BQ76952
from bms_backend.transport import I2CTransport, MockI2CTransport


class LegacyBQ76952Reader:
    """Drop-in replacement exposing i2c.py-equivalent dictionary telemetry."""

    def __init__(self, *, bus: int = 1, address: int = 0x08, use_mock: bool = False) -> None:
        transport = (
            MockI2CTransport(address=address)
            if use_mock
            else I2CTransport(bus=bus, address=address, crc_enabled=False)
        )
        self._device = BQ76952(transport, write_mode_enabled=False)
        self._device.connect()
        self._monitor = MonitoringService(self._device)

    def read_once(self) -> dict[str, Any]:
        frame = self._monitor.poll_once(force_medium=True, force_slow=False)
        assert frame.voltages is not None
        assert frame.current is not None
        assert frame.temperatures is not None
        assert frame.protections is not None
        assert frame.fet_status is not None
        return {
            "cells_mv": frame.voltages.cells_mv,
            "stack_v": frame.voltages.stack_v,
            "pack_v": frame.voltages.pack_pin_v,
            "cc2_ma": frame.current.cc2_ma,
            "int_temp_c": frame.temperatures.internal_c,
            "ts1_temp_c": frame.temperatures.ts1_c,
            "alarm_status_raw": frame.protections.alarm_status.raw,
            "fet_status_raw": frame.fet_status.fet_status_raw,
        }

    def close(self) -> None:
        self._device.close()


def main() -> int:
    parser = argparse.ArgumentParser(description="Legacy i2c.py adapter demo.")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--samples", type=int, default=2)
    args = parser.parse_args()

    reader = LegacyBQ76952Reader(use_mock=args.mock)
    try:
        for i in range(args.samples):
            snap = reader.read_once()
            print(f"[{i + 1}]", snap)
            if i + 1 < args.samples:
                time.sleep(0.25)
    finally:
        reader.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
