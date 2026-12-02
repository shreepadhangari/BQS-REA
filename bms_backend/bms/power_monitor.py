"""Application-derived electrical power calculation service."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class PowerTelemetry:
    """Host-derived instantaneous power from verified BQ76952 Stack V and CC2 I."""

    stack_v: float
    current_a: float
    power_w: float
    direction: str  # "DISCHARGE", "CHARGE", "IDLE"
    source: str = "APPLICATION_DERIVED"
    hardware_supported: bool = False


class PowerMonitor:
    """Computes pack power from verified Stack Voltage and CC2 Current readings."""

    def compute(
        self,
        *,
        stack_mv: float,
        current_ma: float,
        idle_threshold_ma: float = 5.0,
    ) -> PowerTelemetry:
        stack_v = stack_mv / 1000.0
        current_a = current_ma / 1000.0
        power_w = round(stack_v * current_a, 4)

        if abs(current_ma) <= idle_threshold_ma:
            direction = "IDLE"
        elif current_ma < 0:
            direction = "DISCHARGE"
        else:
            direction = "CHARGE"

        return PowerTelemetry(
            stack_v=stack_v,
            current_a=current_a,
            power_w=power_w,
            direction=direction,
        )
