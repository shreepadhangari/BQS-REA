"""Multi-sample BQ76952 calibration manager replicating bqSBB.dll routines."""

from __future__ import annotations

import logging
import struct
import time
from dataclasses import dataclass
from typing import Literal, Optional

from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import SafetyLockError
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)

CAPACITY_GAIN_RATIO = 298261.6178  # Exact multiplier extracted from bqSBB.dll Calbq769x2

_TEMP_OFFSET_SUBCLASS_ADDR: dict[str, tuple[int, int, str]] = {
    "internal": (0x68, 0x91CA, "Internal Temp Offset"),
    "cfetoff": (0x6A, 0x91CB, "CFETOFF Temp Offset"),
    "dfetoff": (0x6C, 0x91CC, "DFETOFF Temp Offset"),
    "alert": (0x6E, 0x91CD, "ALERT Temp Offset"),
    "ts1": (0x70, 0x91CE, "TS1 Temp Offset"),
    "ts2": (0x72, 0x91CF, "TS2 Temp Offset"),
    "ts3": (0x74, 0x91D0, "TS3 Temp Offset"),
    "hdq": (0x76, 0x91D1, "HDQ Temp Offset"),
    "dchg": (0x78, 0x91D2, "DCHG Temp Offset"),
    "ddsg": (0x7A, 0x91D3, "DDSG Temp Offset"),
}


@dataclass(frozen=True)
class CalibrationPreviewItem:
    address_hex: str
    parameter: str
    measured_avg: float
    target: float
    old_value: int | float
    computed_value: int | float
    applied: bool


class CalibrationManager:
    """Replicates bqSBB.dll 10-sample @ 100ms multi-sample calibration formulas."""

    def __init__(
        self,
        device: BQ76952,
        *,
        sample_count: int = 10,
        sample_interval_s: float = 0.1,
    ) -> None:
        if sample_count < 1:
            raise ValueError("sample_count must be >= 1")
        self._device = device
        self._sample_count = sample_count
        self._sample_interval_s = sample_interval_s

    def _capture_dastatus_cell_averages_mv(self) -> list[float]:
        """Average 10 x DASTATUS1..4 cell voltage ADC counts divided by 256 (sar 8)."""
        totals = [0.0] * 16
        for sample_idx in range(self._sample_count):
            for block_idx, sub_code in enumerate((0x0071, 0x0072, 0x0073, 0x0074)):
                payload = self._device.subcommands.execute_read(sub_code)
                vals = struct.unpack("<8i", payload[:32])
                for pair_idx in range(4):
                    cell_idx = block_idx * 4 + pair_idx
                    totals[cell_idx] += vals[pair_idx * 2] / 256.0
            if sample_idx < self._sample_count - 1 and self._sample_interval_s > 0:
                time.sleep(self._sample_interval_s)
        return [t / self._sample_count for t in totals]

    def _capture_read_cal1_averages(self) -> dict[str, float]:
        """Average 10 x READ_CAL1 (0xF081) CC2 (/256) and PACK/Stack/LD counts."""
        sum_cc2 = 0.0
        sum_pack = 0.0
        sum_stack = 0.0
        sum_ld = 0.0
        for sample_idx in range(self._sample_count):
            payload = self._device.subcommands.execute_read(0xF081)
            _, cc2_cnt, pack_cnt, stack_cnt, ld_cnt = struct.unpack("<Hihhh", payload[:12])
            sum_cc2 += cc2_cnt / 256.0
            sum_pack += float(pack_cnt)
            sum_stack += float(stack_cnt)
            sum_ld += float(ld_cnt)
            if sample_idx < self._sample_count - 1 and self._sample_interval_s > 0:
                time.sleep(self._sample_interval_s)
        n = float(self._sample_count)
        return {
            "cc2_avg": sum_cc2 / n,
            "pack_avg": sum_pack / n,
            "stack_avg": sum_stack / n,
            "ld_avg": sum_ld / n,
        }

    def calibrate_cells(
        self,
        targets_mv: dict[int, float],
        *,
        apply: bool = False,
        confirm: bool = False,
    ) -> list[CalibrationPreviewItem]:
        """Compute (and optionally write) Cell 1..16 Gain via DASTATUS1..4 averages."""
        if not targets_mv:
            raise ValueError("targets_mv must specify at least one cell (1..16)")
        for cell_idx in targets_mv:
            if not (1 <= cell_idx <= 16):
                raise ValueError(f"Cell index out of range 1..16: {cell_idx}")

        avg_cells = self._capture_dastatus_cell_averages_mv()
        _, vcell_off = self._device.data_memory.read_param(0x91B0)

        results: list[CalibrationPreviewItem] = []
        updates: dict[int, int] = {}
        for cell_idx, target_mv in sorted(targets_mv.items()):
            raw_mv = avg_cells[cell_idx - 1]
            if abs(raw_mv) < 1e-3:
                raise ValueError(f"Cell {cell_idx} measured ADC average near zero ({raw_mv})")
            dm_addr = 0x9180 + 2 * (cell_idx - 1)
            _, old_gain = self._device.data_memory.read_param(dm_addr)
            new_gain = int(round(((float(target_mv) + float(vcell_off)) / raw_mv) * 65536.0))
            if not (-32767 <= new_gain <= 32767):
                raise ValueError(
                    f"Computed Cell {cell_idx} Gain {new_gain} outside I2 [-32767, 32767]"
                )
            updates[dm_addr] = new_gain
            results.append(
                CalibrationPreviewItem(
                    address_hex=f"0x{dm_addr:04X}",
                    parameter=f"Cell {cell_idx} Gain",
                    measured_avg=round(raw_mv, 3),
                    target=float(target_mv),
                    old_value=old_gain,
                    computed_value=new_gain,
                    applied=False,
                )
            )

        if apply:
            self._commit_calibration_updates(updates, confirm=confirm, label="CELL_GAIN")
            results = [
                CalibrationPreviewItem(**{**r.__dict__, "applied": True}) for r in results
            ]
        return results

    def calibrate_divider(
        self,
        channel: Literal["PACK", "TOS", "LD"],
        target_userv: float,
        *,
        apply: bool = False,
        confirm: bool = False,
    ) -> CalibrationPreviewItem:
        """Compute/apply Pack Gain (0x91A0), TOS Gain (0x91A2), or LD Gain (0x91A4)."""
        cal1 = self._capture_read_cal1_averages()
        _, vdiv_off = self._device.data_memory.read_param(0x91B2)

        channel_map = {
            "PACK": (0x91A0, "Pack Gain", cal1["pack_avg"]),
            "TOS": (0x91A2, "TOS Gain", cal1["stack_avg"]),
            "LD": (0x91A4, "LD Gain", cal1["ld_avg"]),
        }
        dm_addr, name, measured = channel_map[channel]
        if abs(measured) < 1e-3:
            raise ValueError(f"{channel} divider measured count too close to zero ({measured})")

        _, old_gain = self._device.data_memory.read_param(dm_addr)
        new_gain = int(round(((float(target_userv) + float(vdiv_off)) / measured) * 65536.0))
        if not (0 <= new_gain <= 65535):
            raise ValueError(f"Computed {name} {new_gain} outside U2 [0, 65535]")

        if apply:
            self._commit_calibration_updates({dm_addr: new_gain}, confirm=confirm, label=name)

        return CalibrationPreviewItem(
            address_hex=f"0x{dm_addr:04X}",
            parameter=name,
            measured_avg=round(measured, 3),
            target=float(target_userv),
            old_value=old_gain,
            computed_value=new_gain,
            applied=apply,
        )

    def calibrate_board_offset(
        self,
        *,
        confirm_zero_current: bool = False,
        apply: bool = False,
        confirm: bool = False,
    ) -> CalibrationPreviewItem:
        """Calibrate Board Offset (0x91C8) at guaranteed 0 A current."""
        if not confirm_zero_current:
            raise SafetyLockError(
                "Board Offset calibration requires confirm_zero_current=True (verify 0 A flow)"
            )
        cal1 = self._capture_read_cal1_averages()
        _, cc_samples = self._device.data_memory.read_param(0x91C6)
        _, old_off = self._device.data_memory.read_param(0x91C8)
        new_off = int(round(cal1["cc2_avg"] * float(cc_samples)))
        if not (-32768 <= new_off <= 32767):
            raise ValueError(f"Computed Board Offset {new_off} out of I2 range [-32768, 32767]")

        if apply:
            self._commit_calibration_updates({0x91C8: new_off}, confirm=confirm, label="BOARD_OFFSET")

        return CalibrationPreviewItem(
            address_hex="0x91C8",
            parameter="Board Offset",
            measured_avg=round(cal1["cc2_avg"], 4),
            target=0.0,
            old_value=old_off,
            computed_value=new_off,
            applied=apply,
        )

    def calibrate_current_gain(
        self,
        target_ma: float,
        *,
        apply: bool = False,
        confirm: bool = False,
    ) -> list[CalibrationPreviewItem]:
        """Calibrate IEEE-754 CC Gain (0x91A8) and Capacity Gain (0x91AC) from known load."""
        if abs(target_ma) < 10.0:
            raise ValueError("Use a meaningful non-zero reference current (|target_ma| >= 10 mA)")

        cal1 = self._capture_read_cal1_averages()
        _, cc_samples = self._device.data_memory.read_param(0x91C6)
        _, board_off = self._device.data_memory.read_param(0x91C8)
        _, old_cc = self._device.data_memory.read_param(0x91A8)
        _, old_cap = self._device.data_memory.read_param(0x91AC)

        corrected_cnt = cal1["cc2_avg"] - (float(board_off) / max(1.0, float(cc_samples)))
        if abs(corrected_cnt) < 1e-6:
            raise ValueError(f"Zero corrected CC2 counts ({corrected_cnt}); cannot compute gain")

        cc_gain = float(target_ma) / corrected_cnt
        cap_gain = cc_gain * CAPACITY_GAIN_RATIO
        if not (0.01 <= cc_gain <= 1000.0):
            raise ValueError(
                f"Computed CC Gain {cc_gain:.6f} outside valid [0.01, 1000.0] range; check current polarity/load"
            )

        if apply:
            self._commit_calibration_updates(
                {0x91A8: cc_gain, 0x91AC: cap_gain},
                confirm=confirm,
                label="CC_GAIN",
            )

        return [
            CalibrationPreviewItem(
                address_hex="0x91A8",
                parameter="CC Gain",
                measured_avg=round(corrected_cnt, 4),
                target=float(target_ma),
                old_value=round(float(old_cc), 6),
                computed_value=round(cc_gain, 6),
                applied=apply,
            ),
            CalibrationPreviewItem(
                address_hex="0x91AC",
                parameter="Capacity Gain",
                measured_avg=round(corrected_cnt, 4),
                target=float(target_ma),
                old_value=round(float(old_cap), 3),
                computed_value=round(cap_gain, 3),
                applied=apply,
            ),
        ]

    def calibrate_temperature_offset(
        self,
        sensor: str,
        target_c: float,
        *,
        apply: bool = False,
        confirm: bool = False,
    ) -> CalibrationPreviewItem:
        """Calibrate temperature offset (0.1 C I1 step) using exact bqSBB.dll 2732 formula."""
        key = sensor.strip().lower()
        if key not in _TEMP_OFFSET_SUBCLASS_ADDR:
            raise ValueError(f"Unknown temperature sensor channel: {sensor}")
        reg_addr, dm_addr, dm_name = _TEMP_OFFSET_SUBCLASS_ADDR[key]

        _, old_offset_c = self._device.data_memory.read_param(dm_addr)
        old_raw_i1 = int(round(float(old_offset_c) * 10.0))

        raw_sum = 0.0
        for idx in range(self._sample_count):
            raw_sum += float(int(self._device.commands.read_raw_value(reg_addr)))
            if idx < self._sample_count - 1 and self._sample_interval_s > 0:
                time.sleep(self._sample_interval_s)
        avg_0p1k = raw_sum / self._sample_count

        delta_decideg = int(round(float(target_c) * 10.0)) - int(round(avg_0p1k - 2732.0))
        new_raw_i1 = old_raw_i1 + delta_decideg
        new_offset_c = round(new_raw_i1 * 0.1, 1)
        if not (-12.8 <= new_offset_c <= 12.7):
            raise ValueError(
                f"Computed {dm_name} {new_offset_c} C outside I1 [-12.8, 12.7] C range"
            )

        if apply:
            self._commit_calibration_updates({dm_addr: new_offset_c}, confirm=confirm, label=dm_name)

        return CalibrationPreviewItem(
            address_hex=f"0x{dm_addr:04X}",
            parameter=dm_name,
            measured_avg=round((avg_0p1k - 2732.0) / 10.0, 2),
            target=float(target_c),
            old_value=float(old_offset_c),
            computed_value=new_offset_c,
            applied=apply,
        )

    def _commit_calibration_updates(
        self,
        updates: dict[int, int | float],
        *,
        confirm: bool,
        label: str,
    ) -> None:
        self._device.require_write_mode(f"CALIBRATE_{label}")
        if not confirm:
            raise SafetyLockError(f"Applying {label} calibration requires explicit confirm=True")
        with self._device.config_update():
            for addr, val in updates.items():
                self._device.data_memory.write_param(addr, val, verify=True)
        audit_logger.info("Committed calibration updates (%s): %s", label, updates)
