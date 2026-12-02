"""FET control, test mode, and fuse management service for BQ76952."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Literal

from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import SafetyLockError
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


@dataclass(frozen=True)
class FETStatusSnapshot:
    fet_status_raw: int
    manufacturing_status_raw: int
    fet_override_raw: int
    fet_en: bool
    chg_fet_on: bool
    pchg_fet_on: bool
    dsg_fet_on: bool
    pdsg_fet_on: bool
    dchg_pin_asserted: bool
    ddsg_pin_asserted: bool
    alrt_pin_asserted: bool
    chg_test: bool
    dsg_test: bool
    pchg_test: bool
    pdsg_test: bool


class FETController:
    """Controls charge/discharge/precharge FETs with idempotency and safety guards."""

    def __init__(self, device: BQ76952) -> None:
        self._device = device

    def read_status(self) -> FETStatusSnapshot:
        """Read 0x7F FET Status, 0x0057 MANUFACTURINGSTATUS, and 0x0097 FET_CONTROL."""
        fet = self._device.registers.read_decoded_direct(0x7F)
        mfg = self._device.registers.read_manufacturing_status()
        override_raw = self._device.subcommands.execute_read(0x0097)[0]
        return FETStatusSnapshot(
            fet_status_raw=fet.raw,
            manufacturing_status_raw=mfg.raw,
            fet_override_raw=override_raw,
            fet_en=bool(mfg.flags.get("FET_EN", False)),
            chg_fet_on=bool(fet.flags.get("CHG_FET", False)),
            pchg_fet_on=bool(fet.flags.get("PCHG_FET", False)),
            dsg_fet_on=bool(fet.flags.get("DSG_FET", False)),
            pdsg_fet_on=bool(fet.flags.get("PDSG_FET", False)),
            dchg_pin_asserted=bool(fet.flags.get("DCHG_PIN", False)),
            ddsg_pin_asserted=bool(fet.flags.get("DDSG_PIN", False)),
            alrt_pin_asserted=bool(fet.flags.get("ALRT_PIN", False)),
            chg_test=bool(mfg.flags.get("CHG_TEST", False)),
            dsg_test=bool(mfg.flags.get("DSG_TEST", False)),
            pchg_test=bool(mfg.flags.get("PCHG_TEST", False)),
            pdsg_test=bool(mfg.flags.get("PDSG_TEST", False)),
        )

    def set_fet_enable(self, enabled: bool, *, confirm: bool = False) -> FETStatusSnapshot:
        """Set ManufacturingStatus[FET_EN] safely by checking current state before toggling."""
        self._device.require_write_mode("FET_ENABLE")
        if not confirm:
            raise SafetyLockError("Changing FET_EN requires explicit confirm=True")

        current = self.read_status()
        if current.fet_en == bool(enabled):
            return current

        # FET_ENABLE (0x0022) toggles FET_EN; never blindly retry if state changed!
        self._device.subcommands.execute_action(0x0022, confirm_hazardous=True)
        updated = self.read_status()
        audit_logger.info(
            "Toggled FET_ENABLE -> fet_en=%s chg=%s dsg=%s",
            updated.fet_en,
            updated.chg_fet_on,
            updated.dsg_fet_on,
        )
        return updated

    def all_fets_off(self) -> FETStatusSnapshot:
        """Issue 0x0095 ALL_FETS_OFF (safe shutdown of FET paths)."""
        self._device.require_write_mode("ALL_FETS_OFF")
        self._device.subcommands.execute_action(0x0095, confirm_hazardous=True)
        audit_logger.warning("Executed ALL_FETS_OFF (0x0095)")
        return self.read_status()

    def all_fets_on(self, *, confirm_hazardous: bool = False) -> FETStatusSnapshot:
        """Issue 0x0096 ALL_FETS_ON (requires explicit confirmation)."""
        self._device.require_write_mode("ALL_FETS_ON")
        self._device.subcommands.execute_action(
            0x0096, confirm_hazardous=confirm_hazardous
        )
        audit_logger.warning("Executed ALL_FETS_ON (0x0096)")
        return self.read_status()

    def chg_pchg_off(self) -> FETStatusSnapshot:
        """Issue 0x0094 CHG_PCHG_OFF."""
        self._device.require_write_mode("CHG_PCHG_OFF")
        self._device.subcommands.execute_action(0x0094, confirm_hazardous=True)
        audit_logger.info("Executed CHG_PCHG_OFF (0x0094)")
        return self.read_status()

    def dsg_pdsg_off(self) -> FETStatusSnapshot:
        """Issue 0x0093 DSG_PDSG_OFF."""
        self._device.require_write_mode("DSG_PDSG_OFF")
        self._device.subcommands.execute_action(0x0093, confirm_hazardous=True)
        audit_logger.info("Executed DSG_PDSG_OFF (0x0093)")
        return self.read_status()

    def set_fet_control_override(
        self,
        *,
        dsg_off: bool = False,
        pdsg_off: bool = False,
        chg_off: bool = False,
        pchg_off: bool = False,
        confirm: bool = False,
    ) -> FETStatusSnapshot:
        """Write 1-byte host FET override register via 0x0097 FET_CONTROL.

        Bit 0: DSG_OFF, Bit 1: PDSG_OFF, Bit 2: CHG_OFF, Bit 3: PCHG_OFF.
        """
        self._device.require_write_mode("FET_CONTROL")
        if not confirm:
            raise SafetyLockError("Writing 0x0097 FET_CONTROL requires explicit confirm=True")

        mask = (
            (0x01 if dsg_off else 0)
            | (0x02 if pdsg_off else 0)
            | (0x04 if chg_off else 0)
            | (0x08 if pchg_off else 0)
        )
        self._device.subcommands.execute_write(
            0x0097, bytes([mask]), confirm_hazardous=True
        )
        audit_logger.info("Wrote 0x0097 FET_CONTROL mask=0x%02X", mask)
        return self.read_status()

    def toggle_fet_test(
        self,
        target: Literal["CHG", "DSG", "PCHG", "PDSG"],
        *,
        confirm_hazardous: bool = False,
    ) -> FETStatusSnapshot:
        """Toggle Manufacturing FET test bit (0x001C..0x0020) with strict confirmation."""
        self._device.require_write_mode(f"{target}TEST")
        cmd_map = {
            "PDSG": 0x001C,
            "PCHG": 0x001E,
            "CHG": 0x001F,
            "DSG": 0x0020,
        }
        code = cmd_map[target]
        self._device.subcommands.execute_action(
            code, confirm_hazardous=confirm_hazardous
        )
        audit_logger.warning("Toggled manufacturing test %s (0x%04X)", target, code)
        return self.read_status()

    def blow_fuse_toggle(
        self,
        *,
        confirm_hazardous: bool = False,
        confirm_permanent_fuse: bool = False,
    ) -> None:
        """Trigger 0x001D FUSE_TOGGLE with mandatory double confirmation."""
        self._device.require_write_mode("FUSE_TOGGLE")
        if not (confirm_hazardous and confirm_permanent_fuse):
            raise SafetyLockError(
                "FUSE_TOGGLE is hardware-hazardous; both confirm_hazardous=True and "
                "confirm_permanent_fuse=True are required."
            )
        self._device.subcommands.execute_action(0x001D, confirm_hazardous=True)
        audit_logger.critical("Executed 0x001D FUSE_TOGGLE")
