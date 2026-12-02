"""Current and coulomb-counting telemetry service (CC1, CC2, CC3, DASTATUS6)."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

from bms_backend.device.bq76952 import BQ76952, DAUserUnits


@dataclass(frozen=True)
class CurrentTelemetry:
    """Current and coulomb-counter snapshot."""

    cc2_raw: int
    cc2_ma: float
    cc2_a: float
    user_amps_ma_per_lsb: float
    cc1_ma: Optional[float] = None
    cc3_ma: Optional[float] = None
    cc2_counts_raw: Optional[int] = None
    cc3_counts_raw: Optional[int] = None
    accum_charge_userah: Optional[int] = None
    accum_charge_frac: Optional[int] = None
    accum_time_s: Optional[int] = None


class CurrentMonitor:
    """Reads direct CC2 Current (0x3A) and optional DASTATUS5/6 accumulators."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def read(
        self,
        *,
        units: Optional[DAUserUnits] = None,
        include_dastatus: bool = False,
    ) -> CurrentTelemetry:
        """Read CC2 direct current and optionally DASTATUS5/DASTATUS6 high-res counters."""
        active_units = units or self._device.read_da_user_units()
        cc2_raw = int(self._device.commands.read_raw_value(0x3A))
        ua_ma = active_units.user_amps_ma_per_lsb
        cc2_ma = float(cc2_raw) * ua_ma

        if not include_dastatus:
            return CurrentTelemetry(
                cc2_raw=cc2_raw,
                cc2_ma=cc2_ma,
                cc2_a=cc2_ma / 1000.0,
                user_amps_ma_per_lsb=ua_ma,
            )

        da5 = self._device.subcommands.execute_read(0x0075)
        # DASTATUS5 bytes [20..31]: CC3(i16), CC1(i16), CC2_counts(i32), CC3_counts(i32)
        cc3_raw, cc1_raw, cc2_cnt, cc3_cnt = struct.unpack("<hhii", da5[20:32])

        da6 = self._device.subcommands.execute_read(0x0076)
        accum_int, accum_frac, accum_time = struct.unpack("<iII", da6[:12])

        return CurrentTelemetry(
            cc2_raw=cc2_raw,
            cc2_ma=cc2_ma,
            cc2_a=cc2_ma / 1000.0,
            user_amps_ma_per_lsb=ua_ma,
            cc1_ma=float(cc1_raw) * ua_ma,
            cc3_ma=float(cc3_raw) * ua_ma,
            cc2_counts_raw=cc2_cnt,
            cc3_counts_raw=cc3_cnt,
            accum_charge_userah=accum_int,
            accum_charge_frac=accum_frac,
            accum_time_s=accum_time,
        )

    def reset_coulomb_counter(self) -> None:
        """Issue 0x0082 RESET_PASSQ to zero integrated charge and timer."""
        self._device.require_write_mode("RESET_PASSQ")
        self._device.subcommands.execute_action(0x0082)
