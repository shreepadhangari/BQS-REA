"""Optional application-derived State of Charge estimator (NOT a BQ76952 register)."""

from __future__ import annotations

import time
from dataclasses import dataclass
from typing import Optional


# Default generic Li-ion NMC cell OCV curve (mV -> %) for initial anchor
_DEFAULT_OCV_CURVE: tuple[tuple[int, float], ...] = (
    (3000, 0.0),
    (3300, 5.0),
    (3480, 15.0),
    (3600, 30.0),
    (3700, 50.0),
    (3820, 68.0),
    (3950, 82.0),
    (4080, 92.0),
    (4180, 99.0),
    (4200, 100.0),
)


@dataclass(frozen=True)
class SOCEstimate:
    """Software-computed SOC estimate cleanly tagged as application-derived."""

    soc_percent: float
    remaining_mah: float
    nominal_capacity_mah: float
    method: str
    source: str = "APPLICATION_DERIVED"
    hardware_supported: bool = False


class SOCEstimator:
    """Host-side coulomb-counting + resting-OCV SOC estimator.

    The BQ76952 is a battery monitor/protector IC without an onboard Impedance Track
    gas gauge. Results are explicitly marked ``APPLICATION_DERIVED``.
    """

    def __init__(
        self,
        *,
        nominal_capacity_mah: float = 5000.0,
        ocv_curve: tuple[tuple[int, float], ...] = _DEFAULT_OCV_CURVE,
    ) -> None:
        if nominal_capacity_mah <= 0:
            raise ValueError("nominal_capacity_mah must be positive")
        self._capacity_mah = nominal_capacity_mah
        self._ocv_curve = sorted(ocv_curve, key=lambda x: x[0])
        self._remaining_mah: Optional[float] = None
        self._last_update_t: Optional[float] = None
        self._last_method = "uninitialized"

    def estimate_from_ocv(self, cell_mv: float) -> float:
        """Piecewise linear OCV-to-SOC lookup percentage."""
        pts = self._ocv_curve
        if cell_mv <= pts[0][0]:
            return pts[0][1]
        if cell_mv >= pts[-1][0]:
            return pts[-1][1]
        for (v0, s0), (v1, s1) in zip(pts, pts[1:]):
            if v0 <= cell_mv <= v1:
                ratio = (cell_mv - v0) / (v1 - v0)
                return round(s0 + ratio * (s1 - s0), 2)
        return 0.0

    def update(
        self,
        *,
        min_cell_mv: float,
        current_ma: float,
        timestamp_s: Optional[float] = None,
    ) -> SOCEstimate:
        """Integrate CC2 current over dt, anchored initially by resting cell OCV."""
        now = time.monotonic() if timestamp_s is None else timestamp_s
        if self._remaining_mah is None or self._last_update_t is None:
            ocv_pct = self.estimate_from_ocv(min_cell_mv)
            self._remaining_mah = self._capacity_mah * (ocv_pct / 100.0)
            self._last_update_t = now
            self._last_method = "ocv_initial_anchor"
        else:
            dt_s = max(0.0, now - self._last_update_t)
            delta_mah = current_ma * (dt_s / 3600.0)
            self._remaining_mah = min(
                self._capacity_mah,
                max(0.0, self._remaining_mah + delta_mah),
            )
            self._last_update_t = now
            self._last_method = "coulomb_counting"

        pct = round((self._remaining_mah / self._capacity_mah) * 100.0, 2)
        return SOCEstimate(
            soc_percent=pct,
            remaining_mah=round(self._remaining_mah, 3),
            nominal_capacity_mah=self._capacity_mah,
            method=self._last_method,
        )
