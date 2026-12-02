"""Temperature and multifunction thermistor/ADCIN measurement service."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

from bms_backend.device.bq76952 import BQ76952
from bms_backend.utilities.unit_conversion import kelvin_0p1_to_celsius

# Pin channels: (field_name, direct_reg, dm_pin_config_addr or None)
_TEMP_CHANNELS: tuple[tuple[str, int, Optional[int]], ...] = (
    ("internal", 0x68, None),
    ("cfetoff", 0x6A, 0x92FA),
    ("dfetoff", 0x6C, 0x92FB),
    ("alert", 0x6E, 0x92FC),
    ("ts1", 0x70, 0x92FD),
    ("ts2", 0x72, 0x92FE),
    ("ts3", 0x74, 0x92FF),
    ("hdq", 0x76, 0x9300),
    ("dchg", 0x78, 0x9301),
    ("ddsg", 0x7A, 0x9302),
)


@dataclass(frozen=True)
class TemperatureChannelReading:
    channel: str
    register: int
    mode: str  # "THERMISTOR_OR_INT", "ADCIN", "DISABLED_OR_GPIO"
    raw_value: int
    temp_c: Optional[float]
    adcin_mv: Optional[int]


@dataclass(frozen=True)
class TemperatureTelemetry:
    internal_c: float
    ts1_c: Optional[float]
    ts2_c: Optional[float]
    ts3_c: Optional[float]
    channels: dict[str, TemperatureChannelReading]
    active_temps_c: dict[str, float]
    max_temp_c: float
    min_temp_c: float


class TemperatureMonitor:
    """Reads 0x68..0x7A temperature channels respecting pin configuration (temp vs ADCIN)."""

    def __init__(
        self,
        device: BQ76952,
        *,
        bqstudio_compatible: bool = False,
    ) -> None:
        self._device = device
        self._bqstudio_compatible = bqstudio_compatible
        self._pin_modes_cache: Optional[dict[int, int]] = None

    def read_pin_configs(self, *, refresh: bool = False) -> dict[int, int]:
        """Read 0x92FA..0x9302 pin configuration bytes once (or on refresh)."""
        if self._pin_modes_cache is None or refresh:
            raw = self._device.data_memory.read_block(0x92FA, 9)
            self._pin_modes_cache = {0x92FA + idx: raw[idx] for idx in range(9)}
        return self._pin_modes_cache

    def _classify_pin(self, dm_addr: Optional[int], pin_cfgs: dict[int, int]) -> str:
        if dm_addr is None:
            return "INTERNAL"
        cfg = pin_cfgs.get(dm_addr, 0)
        pin_fxn = cfg & 0x03
        if pin_fxn == 0x03:
            # Bits 1:0 = 3 selects Thermistor or ADCIN depending on OPT3/OPT2 (bits 3:2)
            # In BQ76952: PIN_FXN=3 + OPT1:0=0/1 -> Thermistor; PIN_FXN=2 or ADCIN bitmask check:
            # Bit 5:4 / Bit 3:2: 0x03 with OPT[5:4]==01/10 is Thermistor, OPT==00 is ADCIN
            opt5_4 = (cfg >> 4) & 0x03
            opt3_2 = (cfg >> 2) & 0x03
            if opt5_4 == 0 and opt3_2 == 0 and (cfg & 0x0F) == 0x03:
                return "ADCIN"
            return "THERMISTOR"
        if cfg == 0:
            return "DISABLED"
        return "GPIO_OR_ALT"

    def read(
        self,
        *,
        burst: bool = True,
        refresh_pin_configs: bool = False,
    ) -> TemperatureTelemetry:
        """Read all 10 temperature registers 0x68..0x7B cleanly."""
        pin_cfgs = self.read_pin_configs(refresh=refresh_pin_configs)

        if burst:
            raw_block = self._device.commands.read_block(0x68, 20)
            raw_vals = struct.unpack("<10h", raw_block[:20])
        else:
            raw_vals = tuple(
                int(self._device.commands.read_raw_value(reg))
                for _, reg, _ in _TEMP_CHANNELS
            )

        channels: dict[str, TemperatureChannelReading] = {}
        active_temps: dict[str, float] = {}

        for (name, reg, dm_addr), raw_val in zip(_TEMP_CHANNELS, raw_vals):
            mode = self._classify_pin(dm_addr, pin_cfgs)
            if mode == "ADCIN":
                reading = TemperatureChannelReading(
                    channel=name,
                    register=reg,
                    mode=mode,
                    raw_value=raw_val,
                    temp_c=None,
                    adcin_mv=raw_val,
                )
            elif mode in {"INTERNAL", "THERMISTOR"}:
                temp_c = kelvin_0p1_to_celsius(
                    raw_val, bqstudio_compatible=self._bqstudio_compatible
                )
                reading = TemperatureChannelReading(
                    channel=name,
                    register=reg,
                    mode=mode,
                    raw_value=raw_val,
                    temp_c=temp_c,
                    adcin_mv=None,
                )
                active_temps[name] = temp_c
            else:
                reading = TemperatureChannelReading(
                    channel=name,
                    register=reg,
                    mode=mode,
                    raw_value=raw_val,
                    temp_c=None,
                    adcin_mv=None,
                )
            channels[name] = reading

        internal_c = channels["internal"].temp_c
        assert internal_c is not None
        vals_for_minmax = list(active_temps.values()) or [internal_c]

        return TemperatureTelemetry(
            internal_c=internal_c,
            ts1_c=channels["ts1"].temp_c,
            ts2_c=channels["ts2"].temp_c,
            ts3_c=channels["ts3"].temp_c,
            channels=channels,
            active_temps_c=active_temps,
            max_temp_c=max(vals_for_minmax),
            min_temp_c=min(vals_for_minmax),
        )
