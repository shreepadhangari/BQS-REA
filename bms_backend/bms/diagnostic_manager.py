"""Device diagnostics, DASTATUS raw inspection, transport health, and OTP checks."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Any

from bms_backend.device.bq76952 import BQ76952
from bms_backend.device.device_info import DeviceInfo
from bms_backend.device.device_state import DeviceStateSnapshot
from bms_backend.transport.base import TransportStats


@dataclass(frozen=True)
class DiagnosticsReport:
    device_info: DeviceInfo
    device_state: DeviceStateSnapshot
    transport_stats: TransportStats
    crc_enabled: bool
    address_hex: str
    dastatus5_raw_hex: str
    dastatus6_raw_hex: str
    dastatus7_raw_hex: str
    read_cal1: dict[str, int]
    read_failed: list[str]


class DiagnosticManager:
    """Collects non-destructive diagnostic telemetry, raw ADC counts, and bus health."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def read_cal1(self) -> dict[str, int]:
        """Read 0xF081 READ_CAL1 raw ADC calibration frame."""
        payload = self._device.subcommands.execute_read(0xF081)
        counter, cc2_cnt, pack_adc, stack_adc, ld_adc = struct.unpack("<Hihhh", payload[:12])
        return {
            "cal_counter": counter,
            "cc2_counts": cc2_cnt,
            "pack_pin_adc": pack_adc,
            "stack_pin_adc": stack_adc,
            "ld_pin_adc": ld_adc,
        }

    def run_diagnostics(self) -> DiagnosticsReport:
        """Assemble full non-destructive device and communication diagnostics report."""
        info = self._device.read_device_info()
        state = self._device.read_state_snapshot()
        da5 = self._device.subcommands.execute_read(0x0075)
        da6 = self._device.subcommands.execute_read(0x0076)
        da7 = self._device.subcommands.execute_read(0x0077)
        cal1 = self.read_cal1()
        stats = self._device.transport.get_stats()

        return DiagnosticsReport(
            device_info=info,
            device_state=state,
            transport_stats=stats,
            crc_enabled=self._device.transport.crc_enabled,
            address_hex=f"0x{self._device.transport.address:02X}",
            dastatus5_raw_hex=da5.hex(),
            dastatus6_raw_hex=da6.hex(),
            dastatus7_raw_hex=da7.hex(),
            read_cal1=cal1,
            read_failed=[],
        )

    def check_otp_readiness(self) -> dict[str, Any]:
        """Enter/use CONFIG_UPDATE safely to query 0x00A0 OTP_WR_CHECK without writing OTP."""
        if self._device.data_memory.is_in_config_update():
            res = self._device.check_otp_write_readiness()
        else:
            with self._device.config_update():
                res = self._device.check_otp_write_readiness()
        return {
            "raw": res.raw,
            "hex": res.hex_value,
            "ready": bool(res.flags.get("OK", False)),
            "flags": res.flags,
            "active_flags": res.active_flags,
        }
