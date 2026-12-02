"""Grouped asynchronous-safe telemetry polling service for BQ76952."""

from __future__ import annotations

import logging
import threading
import time
from dataclasses import asdict, dataclass, field
from typing import Any, Callable, Optional

from bms_backend.bms.balancing_controller import BalancingController, BalancingStatusSnapshot
from bms_backend.bms.current_monitor import CurrentMonitor, CurrentTelemetry
from bms_backend.bms.fet_controller import FETController, FETStatusSnapshot
from bms_backend.bms.power_monitor import PowerMonitor, PowerTelemetry
from bms_backend.bms.protection_monitor import ProtectionMonitor, ProtectionSnapshot
from bms_backend.bms.soc_estimator import SOCEstimate, SOCEstimator
from bms_backend.bms.temperature_monitor import TemperatureMonitor, TemperatureTelemetry
from bms_backend.bms.voltage_monitor import VoltageMonitor, VoltageTelemetry
from bms_backend.device.bq76952 import BQ76952
from bms_backend.device.device_state import DeviceStateSnapshot
from bms_backend.utilities.config_loader import PollingConfig

logger = logging.getLogger(__name__)


@dataclass
class TelemetryFrame:
    """Unified telemetry snapshot combining fast, medium, and slow polling groups."""

    timestamp_utc: float
    monotonic_s: float
    sequence: int
    voltages: Optional[VoltageTelemetry] = None
    current: Optional[CurrentTelemetry] = None
    power: Optional[PowerTelemetry] = None
    temperatures: Optional[TemperatureTelemetry] = None
    fet_status: Optional[FETStatusSnapshot] = None
    protections: Optional[ProtectionSnapshot] = None
    balancing: Optional[BalancingStatusSnapshot] = None
    device_state: Optional[DeviceStateSnapshot] = None
    soc_estimate: Optional[SOCEstimate] = None
    errors: list[str] = field(default_factory=list)
    stale: bool = False

    def to_dict(self) -> dict[str, Any]:
        """Serialize snapshot cleanly for WebSocket JSON broadcast and REST responses."""
        data = asdict(self)
        if self.device_state is not None:
            data["device_state"]["security_state"] = self.device_state.security_state.value
            data["device_state"]["operating_mode"] = self.device_state.operating_mode.value
        return data


class MonitoringService:
    """Schedules non-conflicting fast/medium/slow polls without fabricating missing values."""

    def __init__(
        self,
        device: BQ76952,
        *,
        config: Optional[PollingConfig] = None,
    ) -> None:
        self._device = device
        self._cfg = config or PollingConfig()

        self.voltages = VoltageMonitor(device, cell_count=self._cfg.cell_count)
        self.current = CurrentMonitor(device)
        self.power = PowerMonitor()
        self.temperatures = TemperatureMonitor(
            device, bqstudio_compatible=self._cfg.bqstudio_temp_zero
        )
        self.fets = FETController(device)
        self.balancing = BalancingController(device)
        self.protections = ProtectionMonitor(device)
        self.soc_estimator = (
            SOCEstimator(nominal_capacity_mah=self._cfg.nominal_capacity_mah)
            if self._cfg.enable_soc_estimator
            else None
        )

        self._lock = threading.RLock()
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._latest: Optional[TelemetryFrame] = None
        self._subscribers: list[Callable[[TelemetryFrame], None]] = []

        self._seq = 0
        self._last_medium_t = 0.0
        self._last_slow_t = 0.0
        self._cached_temps: Optional[TemperatureTelemetry] = None
        self._cached_bal: Optional[BalancingStatusSnapshot] = None
        self._cached_state: Optional[DeviceStateSnapshot] = None
        self._cached_da_units = None

    def subscribe(self, callback: Callable[[TelemetryFrame], None]) -> None:
        with self._lock:
            if callback not in self._subscribers:
                self._subscribers.append(callback)

    def unsubscribe(self, callback: Callable[[TelemetryFrame], None]) -> None:
        with self._lock:
            if callback in self._subscribers:
                self._subscribers.remove(callback)

    def get_latest(self, *, max_age_s: Optional[float] = None) -> Optional[TelemetryFrame]:
        with self._lock:
            if self._latest is None:
                return None
            if max_age_s is not None:
                age = time.monotonic() - self._latest.monotonic_s
                if age > max_age_s:
                    return TelemetryFrame(**{**self._latest.__dict__, "stale": True})
            return self._latest

    def poll_once(
        self,
        *,
        force_medium: bool = False,
        force_slow: bool = False,
        include_dastatus: bool = False,
    ) -> TelemetryFrame:
        """Execute one deterministic poll cycle across due polling tiers."""
        now_mono = time.monotonic()
        now_utc = time.time()
        errors: list[str] = []

        if self._cached_da_units is None or force_slow:
            try:
                self._cached_da_units = self._device.read_da_user_units(refresh=force_slow)
            except Exception as exc:
                errors.append(f"da_units_error: {exc}")

        v_snap: Optional[VoltageTelemetry] = None
        i_snap: Optional[CurrentTelemetry] = None
        p_snap: Optional[PowerTelemetry] = None
        fet_snap: Optional[FETStatusSnapshot] = None
        prot_snap: Optional[ProtectionSnapshot] = None
        soc_snap: Optional[SOCEstimate] = None

        # Fast group: voltages, current, power, FET status, protection status
        try:
            v_snap = self.voltages.read(
                units=self._cached_da_units, refresh_config=force_slow
            )
        except Exception as exc:
            errors.append(f"voltage_error: {exc}")

        try:
            i_snap = self.current.read(
                units=self._cached_da_units,
                include_dastatus=include_dastatus or force_slow,
            )
        except Exception as exc:
            errors.append(f"current_error: {exc}")

        if v_snap is not None and i_snap is not None:
            p_snap = self.power.compute(
                stack_mv=v_snap.stack_mv,
                current_ma=i_snap.cc2_ma,
            )
            if self.soc_estimator is not None:
                soc_snap = self.soc_estimator.update(
                    min_cell_mv=float(v_snap.min_cell_mv),
                    current_ma=i_snap.cc2_ma,
                    timestamp_s=now_mono,
                )

        try:
            fet_snap = self.fets.read_status()
        except Exception as exc:
            errors.append(f"fet_error: {exc}")

        try:
            prot_snap = self.protections.read_status()
        except Exception as exc:
            errors.append(f"protection_error: {exc}")

        # Medium group: temperatures + balancing
        if force_medium or (now_mono - self._last_medium_t >= self._cfg.medium_interval_s):
            try:
                self._cached_temps = self.temperatures.read(
                    refresh_pin_configs=force_slow
                )
            except Exception as exc:
                errors.append(f"temperature_error: {exc}")

            try:
                self._cached_bal = self.balancing.read_status()
            except Exception as exc:
                errors.append(f"balancing_error: {exc}")

            self._last_medium_t = now_mono

        # Slow group: operating/security state snapshot
        if force_slow or (now_mono - self._last_slow_t >= self._cfg.slow_interval_s):
            try:
                self._cached_state = self._device.read_state_snapshot()
            except Exception as exc:
                errors.append(f"state_error: {exc}")
            self._last_slow_t = now_mono

        with self._lock:
            self._seq += 1
            frame = TelemetryFrame(
                timestamp_utc=now_utc,
                monotonic_s=now_mono,
                sequence=self._seq,
                voltages=v_snap,
                current=i_snap,
                power=p_snap,
                temperatures=self._cached_temps,
                fet_status=fet_snap,
                protections=prot_snap,
                balancing=self._cached_bal,
                device_state=self._cached_state,
                soc_estimate=soc_snap,
                errors=errors,
                stale=bool(errors and v_snap is None),
            )
            self._latest = frame
            subscribers = list(self._subscribers)

        for cb in subscribers:
            try:
                cb(frame)
            except Exception as exc:
                logger.warning("Telemetry subscriber error: %s", exc)

        return frame

    def start(self) -> None:
        """Start background polling thread."""
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                return
            self._stop_event.clear()
            self._thread = threading.Thread(
                target=self._run_loop, name="bq76952-poller", daemon=True
            )
            self._thread.start()

    def stop(self, timeout_s: float = 2.0) -> None:
        """Signal background poller to stop and join cleanly."""
        self._stop_event.set()
        if self._thread is not None:
            self._thread.join(timeout=timeout_s)
            self._thread = None

    def _run_loop(self) -> None:
        # Force full initial frame on startup
        self.poll_once(force_medium=True, force_slow=True)
        while not self._stop_event.wait(self._cfg.fast_interval_s):
            try:
                self.poll_once()
            except Exception as exc:
                logger.error("Unexpected monitoring loop failure: %s", exc)
