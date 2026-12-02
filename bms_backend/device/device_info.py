"""BQ76952 device identification and signature models."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DeviceInfo:
    """Static identity, firmware/hardware revision, and OTP status."""

    device_number: int
    device_number_hex: str
    fw_version: str
    fw_version_hex: str
    build_bcd: str
    hw_version: int
    hw_version_hex: str
    irom_signature: int
    static_cfg_signature: int
    drom_signature: int
    security_state: str
    in_config_update: bool
    otp_conditions_valid: bool
