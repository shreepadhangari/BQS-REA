"""Cell balancing status monitoring and manual balancing control service."""

from __future__ import annotations

import logging
import struct
from dataclasses import dataclass

from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import SafetyLockError
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


@dataclass(frozen=True)
class BalancingStatusSnapshot:
    active_cell_mask: int
    active_cells: list[int]
    active_count: int
    cb_set_lvl_mv: int
    cell_balance_times_s: list[int]
    balancing_config_raw: int


class BalancingController:
    """Monitors and controls cell balancing via MAC subcommands 0x0083..0x0087."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def read_status(self) -> BalancingStatusSnapshot:
        """Read active mask, target threshold, active count, and 16-cell accum timers."""
        active_mask = int.from_bytes(
            self._device.subcommands.execute_read(0x0083)[:2], "little"
        )
        set_lvl_mv = int.from_bytes(
            self._device.subcommands.execute_read(0x0084)[:2], "little"
        )
        active_cnt = int.from_bytes(
            self._device.subcommands.execute_read(0x0085)[:2], "little"
        )
        cb2 = self._device.subcommands.execute_read(0x0086)
        cb3 = self._device.subcommands.execute_read(0x0087)
        times_s = list(struct.unpack("<8I", cb2[:32])) + list(struct.unpack("<8I", cb3[:32]))
        _, cb_cfg = self._device.data_memory.read_param_raw(0x9335)

        active_cells = [i + 1 for i in range(16) if (active_mask >> i) & 0x01]
        return BalancingStatusSnapshot(
            active_cell_mask=active_mask,
            active_cells=active_cells,
            active_count=active_cnt,
            cb_set_lvl_mv=set_lvl_mv,
            cell_balance_times_s=times_s,
            balancing_config_raw=int(cb_cfg),
        )

    def set_active_cells(
        self,
        cell_mask: int,
        *,
        confirm: bool = False,
    ) -> BalancingStatusSnapshot:
        """Start or update host-controlled balancing cells via 0x0083 CB_ACTIVE_CELLS."""
        self._device.require_write_mode("CB_ACTIVE_CELLS")
        if cell_mask != 0 and not confirm:
            raise SafetyLockError(
                "Activating cell balancing requires explicit confirm=True"
            )
        if not (0 <= cell_mask <= 0xFFFF):
            raise ValueError(f"cell_mask out of 16-bit range: 0x{cell_mask:X}")

        self._device.subcommands.execute_write(
            0x0083, struct.pack("<H", cell_mask), confirm_hazardous=True
        )
        audit_logger.info("Set CB_ACTIVE_CELLS mask=0x%04X", cell_mask)
        return self.read_status()

    def set_balance_level(
        self,
        threshold_mv: int,
        *,
        confirm: bool = False,
    ) -> BalancingStatusSnapshot:
        """Configure autonomous/voltage-target balancing level via 0x0084 CB_SET_LVL."""
        self._device.require_write_mode("CB_SET_LVL")
        if not confirm:
            raise SafetyLockError("Setting CB_SET_LVL requires explicit confirm=True")
        if not (0 <= threshold_mv <= 5500):
            raise ValueError(f"CB_SET_LVL out of plausible cell mV range: {threshold_mv}")

        self._device.subcommands.execute_write(
            0x0084, struct.pack("<H", threshold_mv), confirm_hazardous=True
        )
        audit_logger.info("Set CB_SET_LVL threshold=%d mV", threshold_mv)
        return self.read_status()

    def stop_balancing(self) -> BalancingStatusSnapshot:
        """Disable host-driven active cell balancing (0x0083 <- 0x0000)."""
        return self.set_active_cells(0x0000, confirm=True)
