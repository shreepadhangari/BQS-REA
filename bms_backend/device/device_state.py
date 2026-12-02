"""BQ76952 operating mode, security state, and decoded status snapshot models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from typing import Any


class SecurityState(str, Enum):
    UNINITIALIZED = "UNINITIALIZED"
    FULLACCESS = "FULLACCESS"
    UNSEALED = "UNSEALED"
    SEALED = "SEALED"


class OperatingMode(str, Enum):
    NORMAL = "NORMAL"
    SLEEP = "SLEEP"
    DEEPSLEEP = "DEEPSLEEP"
    CONFIG_UPDATE = "CONFIG_UPDATE"
    SHUTDOWN_PENDING = "SHUTDOWN_PENDING"
    SEALED = "SEALED"
    PERMANENT_FAIL = "PERMANENT_FAIL"


@dataclass(frozen=True)
class DeviceStateSnapshot:
    """Snapshot of operating mode, security level, FET pins, and DA scaling."""

    security_state: SecurityState
    operating_mode: OperatingMode
    control_status_raw: int
    battery_status_raw: int
    fet_status_raw: int
    manufacturing_status_raw: int
    in_config_update: bool
    sleep_mode: bool
    sleep_enabled: bool
    deep_sleep: bool
    permanent_fail: bool
    safety_fault: bool
    fet_en: bool
    chg_fet_on: bool
    dsg_fet_on: bool
    pchg_fet_on: bool
    pdsg_fet_on: bool
    otp_valid: bool
    otp_pending: bool
    control_flags: dict[str, Any]
    battery_flags: dict[str, Any]
    fet_flags: dict[str, Any]
    manufacturing_flags: dict[str, Any]


def derive_operating_mode(
    control_flags: dict[str, Any],
    battery_flags: dict[str, Any],
) -> OperatingMode:
    """Derive primary BQ76952 operating mode from Control & Battery status flags."""
    if battery_flags.get("CFGUPDATE"):
        return OperatingMode.CONFIG_UPDATE
    if battery_flags.get("PF"):
        return OperatingMode.PERMANENT_FAIL
    if battery_flags.get("SD_CMD"):
        return OperatingMode.SHUTDOWN_PENDING
    if control_flags.get("DEEPSLEEP"):
        return OperatingMode.DEEPSLEEP
    if battery_flags.get("SLEEP"):
        return OperatingMode.SLEEP
    if battery_flags.get("SEC1:SEC0") == "SEALED":
        return OperatingMode.SEALED
    return OperatingMode.NORMAL
