"""Utility helpers: spec loader, config loader, logging setup, unit conversion."""

from bms_backend.utilities.config_loader import (
    APIConfig,
    AppConfig,
    I2CConfig,
    LoggingConfig,
    PollingConfig,
    SafetyConfig,
    load_config,
)
from bms_backend.utilities.logging_setup import (
    AUDIT_LOGGER_NAME,
    COMM_LOGGER_NAME,
    setup_logging,
)
from bms_backend.utilities.spec_loader import (
    BitfieldSpec,
    DataMemoryParamSpec,
    DeviceSpec,
    DirectCommandSpec,
    SubcommandSpec,
    load_device_spec,
)
from bms_backend.utilities.unit_conversion import (
    celsius_to_kelvin_0p1,
    kelvin_0p1_to_celsius,
    ma_to_amps,
    mv_to_volts,
    physical_to_raw,
    raw_to_physical,
    userv_10mv_to_volts,
)

__all__ = [
    "APIConfig",
    "AUDIT_LOGGER_NAME",
    "AppConfig",
    "BitfieldSpec",
    "COMM_LOGGER_NAME",
    "DataMemoryParamSpec",
    "DeviceSpec",
    "DirectCommandSpec",
    "I2CConfig",
    "LoggingConfig",
    "PollingConfig",
    "SafetyConfig",
    "SubcommandSpec",
    "celsius_to_kelvin_0p1",
    "kelvin_0p1_to_celsius",
    "load_config",
    "load_device_spec",
    "ma_to_amps",
    "mv_to_volts",
    "physical_to_raw",
    "raw_to_physical",
    "setup_logging",
    "userv_10mv_to_volts",
]
