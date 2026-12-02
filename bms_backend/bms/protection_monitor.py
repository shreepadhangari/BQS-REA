"""Protection, Permanent Fail, alarm monitoring, and fault recovery service."""

from __future__ import annotations

import logging
import struct
from dataclasses import dataclass
from typing import Literal

from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import SafetyLockError
from bms_backend.protocol.register_engine import DecodedRegister
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


@dataclass(frozen=True)
class ProtectionSnapshot:
    safety_alert_a: DecodedRegister
    safety_status_a: DecodedRegister
    safety_alert_b: DecodedRegister
    safety_status_b: DecodedRegister
    safety_alert_c: DecodedRegister
    safety_status_c: DecodedRegister
    pf_alert_a: DecodedRegister
    pf_status_a: DecodedRegister
    pf_alert_b: DecodedRegister
    pf_status_b: DecodedRegister
    pf_alert_c: DecodedRegister
    pf_status_c: DecodedRegister
    pf_alert_d: DecodedRegister
    pf_status_d: DecodedRegister
    alarm_status: DecodedRegister
    alarm_raw_status: DecodedRegister
    alarm_enable: DecodedRegister
    any_safety_alert: bool
    any_safety_fault: bool
    any_pf_alert: bool
    any_pf_fault: bool
    active_safety_faults: list[str]
    active_pf_faults: list[str]


@dataclass(frozen=True)
class FaultSnapshotVoltages:
    cuv_snapshot_mv: list[int]
    cov_snapshot_mv: list[int]


class ProtectionMonitor:
    """Monitors BQ76952 Safety A/B/C, PF A/B/C/D, Alarm registers, and fault recovery."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def read_status(self) -> ProtectionSnapshot:
        """Read and decode all Safety, PF, and Alarm direct registers."""
        reg = self._device.registers
        sa_a = reg.read_decoded_direct(0x02)
        ss_a = reg.read_decoded_direct(0x03)
        sa_b = reg.read_decoded_direct(0x04)
        ss_b = reg.read_decoded_direct(0x05)
        sa_c = reg.read_decoded_direct(0x06)
        ss_c = reg.read_decoded_direct(0x07)

        pa_a = reg.read_decoded_direct(0x0A)
        ps_a = reg.read_decoded_direct(0x0B)
        pa_b = reg.read_decoded_direct(0x0C)
        ps_b = reg.read_decoded_direct(0x0D)
        pa_c = reg.read_decoded_direct(0x0E)
        ps_c = reg.read_decoded_direct(0x0F)
        pa_d = reg.read_decoded_direct(0x10)
        ps_d = reg.read_decoded_direct(0x11)

        al_st = reg.read_decoded_direct(0x62)
        al_raw = reg.read_decoded_direct(0x64)
        al_en = reg.read_decoded_direct(0x66)

        safety_faults = (
            ss_a.active_flags + ss_b.active_flags + ss_c.active_flags
        )
        pf_faults = (
            ps_a.active_flags
            + ps_b.active_flags
            + ps_c.active_flags
            + ps_d.active_flags
        )
        any_s_alert = bool(sa_a.raw or sa_b.raw or sa_c.raw)
        any_p_alert = bool(pa_a.raw or pa_b.raw or pa_c.raw or pa_d.raw)

        return ProtectionSnapshot(
            safety_alert_a=sa_a,
            safety_status_a=ss_a,
            safety_alert_b=sa_b,
            safety_status_b=ss_b,
            safety_alert_c=sa_c,
            safety_status_c=ss_c,
            pf_alert_a=pa_a,
            pf_status_a=ps_a,
            pf_alert_b=pa_b,
            pf_status_b=ps_b,
            pf_alert_c=pa_c,
            pf_status_c=ps_c,
            pf_alert_d=pa_d,
            pf_status_d=ps_d,
            alarm_status=al_st,
            alarm_raw_status=al_raw,
            alarm_enable=al_en,
            any_safety_alert=any_s_alert,
            any_safety_fault=bool(safety_faults),
            any_pf_alert=any_p_alert,
            any_pf_fault=bool(pf_faults),
            active_safety_faults=safety_faults,
            active_pf_faults=pf_faults,
        )

    def read_fault_snapshots(self) -> FaultSnapshotVoltages:
        """Read 0x0080 CUV_SNAPSHOT and 0x0081 COV_SNAPSHOT cell voltages."""
        cuv_raw = self._device.subcommands.execute_read(0x0080)
        cov_raw = self._device.subcommands.execute_read(0x0081)
        return FaultSnapshotVoltages(
            cuv_snapshot_mv=list(struct.unpack("<16h", cuv_raw[:32])),
            cov_snapshot_mv=list(struct.unpack("<16h", cov_raw[:32])),
        )

    def read_saved_pf_status(self) -> dict[str, int]:
        """Read 0x0053 SAVED_PF_STATUS from OTP/non-volatile PF capture."""
        raw = self._device.subcommands.execute_read(0x0053)
        return {
            "pf_status_a": raw[0],
            "pf_status_b": raw[1],
            "pf_status_c": raw[2],
            "pf_status_d": raw[3],
            "flags": raw[4] if len(raw) > 4 else 0,
        }

    def clear_alarms(self, mask: int = 0xFFFF) -> None:
        """Write-1-to-clear Alarm Status (0x62)."""
        self._device.require_write_mode("CLEAR_ALARM_STATUS")
        self._device.commands.clear_alarm_flags(mask)
        audit_logger.info("Cleared AlarmStatus mask=0x%04X", mask & 0xFFFF)

    def recover_latch(
        self,
        latch: Literal["OCDL", "SCDL", "PTO"],
        *,
        confirm: bool = False,
    ) -> ProtectionSnapshot:
        """Issue latched fault recovery command (0x009B, 0x009C, 0x008A)."""
        self._device.require_write_mode(f"{latch}_RECOVER")
        if not confirm:
            raise SafetyLockError(f"Recovering {latch} latch requires confirm=True")
        cmd_map = {"PTO": 0x008A, "OCDL": 0x009B, "SCDL": 0x009C}
        self._device.subcommands.execute_action(cmd_map[latch], confirm_hazardous=True)
        audit_logger.warning("Executed %s_RECOVER (0x%04X)", latch, cmd_map[latch])
        return self.read_status()

    def reset_permanent_fail(self, *, confirm_hazardous: bool = False) -> ProtectionSnapshot:
        """Issue 0x0029 PF_RESET (requires explicit hazardous confirmation)."""
        self._device.require_write_mode("PF_RESET")
        self._device.subcommands.execute_action(0x0029, confirm_hazardous=confirm_hazardous)
        audit_logger.critical("Executed 0x0029 PF_RESET")
        return self.read_status()
