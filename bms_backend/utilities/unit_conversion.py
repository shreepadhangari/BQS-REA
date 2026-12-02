"""Deterministic unit conversions for BQ76952 telemetry and Data Memory."""

from __future__ import annotations

KELVIN_TO_CELSIUS_EXACT = 273.15
KELVIN_TO_CELSIUS_BQSTUDIO_DECIDEG = 2732  # 0.1 K zero-C offset observed in bqSBB.dll


def kelvin_0p1_to_celsius(raw_0p1k: int, *, bqstudio_compatible: bool = False) -> float:
    """Convert 0.1 K raw temperature integer to degrees Celsius.

    ``i2c.py`` and SI standard use ``raw * 0.1 - 273.15`` while ``bqSBB.dll``
    calibration math uses ``(raw - 2732) / 10.0``.
    """
    if bqstudio_compatible:
        return round((raw_0p1k - KELVIN_TO_CELSIUS_BQSTUDIO_DECIDEG) / 10.0, 2)
    return round(raw_0p1k * 0.1 - KELVIN_TO_CELSIUS_EXACT, 2)


def celsius_to_kelvin_0p1(temp_c: float, *, bqstudio_compatible: bool = False) -> int:
    """Convert degrees Celsius to 0.1 K integer units."""
    offset = (
        KELVIN_TO_CELSIUS_BQSTUDIO_DECIDEG / 10.0
        if bqstudio_compatible
        else KELVIN_TO_CELSIUS_EXACT
    )
    return int(round((temp_c + offset) * 10.0))


def mv_to_volts(millivolts: float) -> float:
    """Convert millivolts to volts."""
    return millivolts / 1000.0


def userv_10mv_to_volts(raw_10mv: float) -> float:
    """Convert BQ76952 default userV (10 mV/LSB) to volts."""
    return raw_10mv * 0.01


def ma_to_amps(milliamps: float) -> float:
    """Convert milliamps to amps."""
    return milliamps / 1000.0


def raw_to_physical(raw: int | float, scale: float = 1.0, offset: float = 0.0) -> float:
    """Convert raw register integer/float into engineering units."""
    return float(raw) * scale + offset


def physical_to_raw(physical: float, scale: float = 1.0, offset: float = 0.0) -> float:
    """Convert physical engineering value back into raw register units."""
    if scale == 0.0:
        raise ValueError("Scale factor cannot be zero")
    return (physical - offset) / scale
