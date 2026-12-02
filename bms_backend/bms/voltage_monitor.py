"""Voltage telemetry service: cell 1..16, stack, PACK, LD, and DASTATUS1..5."""

from __future__ import annotations

import struct
from dataclasses import dataclass
from typing import Optional

from bms_backend.device.bq76952 import BQ76952, DAUserUnits


@dataclass(frozen=True)
class VoltageTelemetry:
    """Verified voltage snapshot from BQ76952 direct registers."""

    cells_mv: list[int]
    active_cell_indices: list[int]
    stack_mv: float
    stack_v: float
    pack_pin_mv: float
    pack_pin_v: float
    ld_pin_mv: float
    ld_pin_v: float
    sum_cells_mv: int
    min_cell_mv: int
    max_cell_mv: int
    min_cell_index: int
    max_cell_index: int
    delta_cell_mv: int
    avg_cell_mv: float
    user_volts_mv_per_lsb: float
    vcell_mode_mask: int


@dataclass(frozen=True)
class HighResVoltageCounts:
    """Raw 32-bit and 16-bit shifted (>>8) ADC voltage counts from DASTATUS1..5."""

    cell_counts_raw: list[int]
    cell_adc_16bit_counts: list[float]
    vreg18_counts: int
    vss_counts: int
    max_cell_mv: int
    min_cell_mv: int
    battery_voltage_sum_userv: int


class VoltageMonitor:
    """Reads cell, stack, pack, and LD voltages and computes pack balance statistics."""

    def __init__(self, device: BQ76952, *, cell_count: int = 16) -> None:
        if not (3 <= cell_count <= 16):
            raise ValueError(f"BQ76952 supports 3..16 cells, got {cell_count}")
        self._device = device
        self._cell_count = cell_count
        self._cached_vcell_mode: Optional[int] = None

    def read_vcell_mode(self, *, refresh: bool = False) -> int:
        if self._cached_vcell_mode is None or refresh:
            _, val = self._device.data_memory.read_param_raw(0x9304)
            self._cached_vcell_mode = int(val) & 0xFFFF
        return self._cached_vcell_mode

    def _active_cell_mask(self, vcell_mode: int) -> list[int]:
        if vcell_mode == 0:
            return list(range(1, self._cell_count + 1))
        return [idx + 1 for idx in range(16) if (vcell_mode >> idx) & 0x01]

    def read(
        self,
        *,
        units: Optional[DAUserUnits] = None,
        burst: bool = True,
        refresh_config: bool = False,
    ) -> VoltageTelemetry:
        """Read Cell 1..16 (0x14..0x32), Stack (0x34), PACK (0x36), LD (0x38)."""
        active_units = units or self._device.read_da_user_units(refresh=refresh_config)
        vcell_mode = self.read_vcell_mode(refresh=refresh_config)

        if burst:
            # Contiguous 0x14..0x39 inclusive = 38 bytes (16 cells + Stack + PACK + LD)
            raw_block = self._device.commands.read_block(0x14, 38)
            all_cells = list(struct.unpack("<16h", raw_block[:32]))
            stack_raw, pack_raw, ld_raw = struct.unpack("<hhh", raw_block[32:38])
        else:
            all_cells = [
                int(self._device.commands.read_raw_value(0x14 + 2 * i))
                for i in range(16)
            ]
            stack_raw = int(self._device.commands.read_raw_value(0x34))
            pack_raw = int(self._device.commands.read_raw_value(0x36))
            ld_raw = int(self._device.commands.read_raw_value(0x38))

        active_indices = self._active_cell_mask(vcell_mode)
        active_mv = [all_cells[idx - 1] for idx in active_indices] or all_cells

        min_mv = min(active_mv)
        max_mv = max(active_mv)
        min_idx = active_indices[active_mv.index(min_mv)] if active_indices else 1
        max_idx = active_indices[active_mv.index(max_mv)] if active_indices else 1
        sum_mv = sum(active_mv)

        uv_mv = active_units.user_volts_mv_per_lsb
        stack_mv = float(stack_raw) * uv_mv
        pack_mv = float(pack_raw) * uv_mv
        ld_mv = float(ld_raw) * uv_mv

        return VoltageTelemetry(
            cells_mv=all_cells,
            active_cell_indices=active_indices,
            stack_mv=stack_mv,
            stack_v=stack_mv / 1000.0,
            pack_pin_mv=pack_mv,
            pack_pin_v=pack_mv / 1000.0,
            ld_pin_mv=ld_mv,
            ld_pin_v=ld_mv / 1000.0,
            sum_cells_mv=sum_mv,
            min_cell_mv=min_mv,
            max_cell_mv=max_mv,
            min_cell_index=min_idx,
            max_cell_index=max_idx,
            delta_cell_mv=max_mv - min_mv,
            avg_cell_mv=sum_mv / len(active_mv),
            user_volts_mv_per_lsb=uv_mv,
            vcell_mode_mask=vcell_mode,
        )

    def read_high_res_counts(self) -> HighResVoltageCounts:
        """Read 32-bit voltage ADC counts via DASTATUS1..4 and DASTATUS5."""
        cell_counts: list[int] = []
        for sub_code in (0x0071, 0x0072, 0x0073, 0x0074):
            payload = self._device.subcommands.execute_read(sub_code)
            vals = struct.unpack("<8i", payload[:32])
            for idx in range(0, 8, 2):
                cell_counts.append(vals[idx])

        da5 = self._device.subcommands.execute_read(0x0075)
        vreg18, vss, max_c, min_c, vsum = struct.unpack("<hhhhH", da5[:10])
        return HighResVoltageCounts(
            cell_counts_raw=cell_counts,
            cell_adc_16bit_counts=[round(c / 256.0, 4) for c in cell_counts],
            vreg18_counts=vreg18,
            vss_counts=vss,
            max_cell_mv=max_c,
            min_cell_mv=min_c,
            battery_voltage_sum_userv=vsum,
        )
