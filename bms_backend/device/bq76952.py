"""Unified high-level BQ76952 device driver with CONFIG_UPDATE and safety gating."""

from __future__ import annotations

import logging
import struct
import time
from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator, Optional

from bms_backend.device.device_info import DeviceInfo
from bms_backend.device.device_state import (
    DeviceStateSnapshot,
    SecurityState,
    derive_operating_mode,
)
from bms_backend.exceptions import ConfigUpdateError, SafetyLockError
from bms_backend.protocol.command_engine import CommandEngine
from bms_backend.protocol.data_memory_engine import DataMemoryEngine
from bms_backend.protocol.register_engine import DecodedRegister, RegisterEngine
from bms_backend.protocol.subcommand_engine import SubcommandEngine
from bms_backend.transport.base import BaseI2CTransport
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME
from bms_backend.utilities.spec_loader import DeviceSpec, load_device_spec

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)
logger = logging.getLogger(__name__)

# User-units scaling map from TI BQ76952 DA Configuration (0x9303)
_USER_AMPS_MA_BY_CODE: dict[int, float] = {
    0: 0.1,   # deci-mA
    1: 1.0,   # mA (TI default 0x05)
    2: 10.0,  # cA
    3: 100.0, # dA
}


@dataclass(frozen=True)
class DAUserUnits:
    """Active userV and userA scaling derived from Data Memory 0x9303 DA Configuration."""

    da_config_raw: int
    user_volts_mv_per_lsb: float
    user_amps_ma_per_lsb: float
    user_power_mw_per_lsb: float


class BQ76952:
    """Facade composing I2C transport, protocol engines, write gating, and chip state."""

    def __init__(
        self,
        transport: BaseI2CTransport,
        *,
        spec: Optional[DeviceSpec] = None,
        write_mode_enabled: bool = False,
        enforce_bounds: bool = True,
        poll_timeout_s: float = 0.25,
    ) -> None:
        self._transport = transport
        self._spec = spec or load_device_spec()
        self._write_mode_enabled = write_mode_enabled

        self.commands = CommandEngine(transport, self._spec)
        self.subcommands = SubcommandEngine(
            transport, self._spec, poll_timeout_s=poll_timeout_s
        )
        self.registers = RegisterEngine(self.commands, self.subcommands, self._spec)
        self.data_memory = DataMemoryEngine(
            self.commands,
            self.subcommands,
            self._spec,
            enforce_bounds=enforce_bounds,
        )
        self._cached_user_units: Optional[DAUserUnits] = None

    @property
    def transport(self) -> BaseI2CTransport:
        return self._transport

    @property
    def spec(self) -> DeviceSpec:
        return self._spec

    @property
    def write_mode_enabled(self) -> bool:
        return self._write_mode_enabled

    def enable_write_mode(self, enabled: bool = True, *, reason: str = "") -> None:
        """Explicitly enable or disable Data Memory and control write capability."""
        self._write_mode_enabled = bool(enabled)
        audit_logger.info(
            "Write mode %s (reason=%s)",
            "ENABLED" if self._write_mode_enabled else "DISABLED",
            reason or "unspecified",
        )

    def require_write_mode(self, action: str) -> None:
        """Raise SafetyLockError if backend is in read-only safe mode."""
        if not self._write_mode_enabled:
            raise SafetyLockError(
                f"Blocked '{action}': backend is in READ_ONLY_MODE. "
                "Call enable_write_mode(True) or pass --allow-writes explicitly."
            )

    def connect(self) -> DeviceInfo:
        """Open transport if closed and verify BQ76952 device identity."""
        if not self._transport.is_open:
            self._transport.open()
        return self.read_device_info()

    def close(self) -> None:
        """Close underlying I2C transport."""
        self._transport.close()

    def read_device_info(self) -> DeviceInfo:
        """Query BQ76952 identity, firmware/hardware revisions, and ROM signatures."""
        dev_raw = int.from_bytes(self.subcommands.execute_read(0x0001)[:2], "little")
        fw = self.subcommands.decode_fw_version(self.subcommands.execute_read(0x0002))
        hw_raw = int.from_bytes(self.subcommands.execute_read(0x0003)[:2], "little")
        irom = int.from_bytes(self.subcommands.execute_read(0x0004)[:2], "little")
        scfg = int.from_bytes(self.subcommands.execute_read(0x0005)[:2], "little")
        drom = int.from_bytes(self.subcommands.execute_read(0x0009)[:2], "little")
        batt = self.registers.read_decoded_direct(0x12)

        return DeviceInfo(
            device_number=dev_raw,
            device_number_hex=f"0x{dev_raw:04X}",
            fw_version=str(fw["fw_version"]),
            fw_version_hex=str(fw["fw_version_hex"]),
            build_bcd=str(fw["build_bcd"]),
            hw_version=hw_raw,
            hw_version_hex=f"0x{hw_raw:04X}",
            irom_signature=irom,
            static_cfg_signature=scfg,
            drom_signature=drom,
            security_state=str(batt.flags.get("SEC1:SEC0", "UNKNOWN")),
            in_config_update=bool(batt.flags.get("CFGUPDATE", False)),
            otp_conditions_valid=bool(batt.flags.get("OTPB", False)),
        )

    def read_state_snapshot(self) -> DeviceStateSnapshot:
        """Read and decode Control, Battery, FET, and Manufacturing status registers."""
        ctrl = self.registers.read_decoded_direct(0x00)
        batt = self.registers.read_decoded_direct(0x12)
        fet = self.registers.read_decoded_direct(0x7F)
        mfg = self.registers.read_manufacturing_status()

        sec_str = str(batt.flags.get("SEC1:SEC0", "UNINITIALIZED"))
        sec_enum = SecurityState(sec_str)
        op_mode = derive_operating_mode(ctrl.flags, batt.flags)

        return DeviceStateSnapshot(
            security_state=sec_enum,
            operating_mode=op_mode,
            control_status_raw=ctrl.raw,
            battery_status_raw=batt.raw,
            fet_status_raw=fet.raw,
            manufacturing_status_raw=mfg.raw,
            in_config_update=bool(batt.flags.get("CFGUPDATE", False)),
            sleep_mode=bool(batt.flags.get("SLEEP", False)),
            sleep_enabled=bool(batt.flags.get("SLEEP_EN", False)),
            deep_sleep=bool(ctrl.flags.get("DEEPSLEEP", False)),
            permanent_fail=bool(batt.flags.get("PF", False)),
            safety_fault=bool(batt.flags.get("SS", False)),
            fet_en=bool(mfg.flags.get("FET_EN", False)),
            chg_fet_on=bool(fet.flags.get("CHG_FET", False)),
            dsg_fet_on=bool(fet.flags.get("DSG_FET", False)),
            pchg_fet_on=bool(fet.flags.get("PCHG_FET", False)),
            pdsg_fet_on=bool(fet.flags.get("PDSG_FET", False)),
            otp_valid=bool(batt.flags.get("OTPB", False)),
            otp_pending=bool(batt.flags.get("OTPW", False)),
            control_flags=ctrl.flags,
            battery_flags=batt.flags,
            fet_flags=fet.flags,
            manufacturing_flags=mfg.flags,
        )

    def read_da_user_units(self, *, refresh: bool = False) -> DAUserUnits:
        """Inspect 0x9303 DA Configuration to determine active userV and userA scaling."""
        if self._cached_user_units is not None and not refresh:
            return self._cached_user_units
        _, val = self.data_memory.read_param_raw(0x9303)
        raw_cfg = int(val)
        user_volts_mv = 10.0 if (raw_cfg & 0x04) else 1.0
        user_amps_ma = _USER_AMPS_MA_BY_CODE.get(raw_cfg & 0x03, 1.0)
        # Power unit depends on current unit (10 mW for userA=1mA/0.1mA, etc.)
        user_power_mw = 10.0 * user_amps_ma if user_amps_ma >= 1.0 else 10.0
        units = DAUserUnits(
            da_config_raw=raw_cfg,
            user_volts_mv_per_lsb=user_volts_mv,
            user_amps_ma_per_lsb=user_amps_ma,
            user_power_mw_per_lsb=user_power_mw,
        )
        self._cached_user_units = units
        return units

    def invalidate_cached_units(self) -> None:
        self._cached_user_units = None

    def read_battery_status(self) -> DecodedRegister:
        return self.registers.read_decoded_direct(0x12)

    def unseal(self, key_step1: int = 0x0414, key_step2: int = 0x3672) -> SecurityState:
        """Send 2-step Unseal key words directly to 0x3E/0x3F per TI security sequence."""
        self.require_write_mode("UNSEAL")
        self._transport.write_register(0x3E, struct.pack("<H", key_step1), idempotent=False)
        time.sleep(0.002)
        self._transport.write_register(0x3E, struct.pack("<H", key_step2), idempotent=False)
        time.sleep(0.005)
        state = SecurityState(str(self.read_battery_status().flags.get("SEC1:SEC0")))
        audit_logger.info("UNSEAL sequence sent -> security_state=%s", state.value)
        return state

    def full_access(self, key_step1: int = 0xFFFF, key_step2: int = 0xFFFF) -> SecurityState:
        """Send 2-step Full-Access key words directly to 0x3E/0x3F."""
        self.require_write_mode("FULLACCESS")
        self._transport.write_register(0x3E, struct.pack("<H", key_step1), idempotent=False)
        time.sleep(0.002)
        self._transport.write_register(0x3E, struct.pack("<H", key_step2), idempotent=False)
        time.sleep(0.005)
        state = SecurityState(str(self.read_battery_status().flags.get("SEC1:SEC0")))
        audit_logger.info("FULLACCESS sequence sent -> security_state=%s", state.value)
        return state

    def seal(self, *, confirm: bool = False) -> SecurityState:
        """Transition BQ76952 into SEALED state (0x0030)."""
        self.require_write_mode("SEAL")
        self.subcommands.execute_action(0x0030, confirm_hazardous=confirm)
        state = SecurityState(str(self.read_battery_status().flags.get("SEC1:SEC0")))
        audit_logger.info("SEAL executed -> security_state=%s", state.value)
        return state

    def enter_config_update(self, *, timeout_s: float = 0.5) -> bool:
        """Enter CONFIG_UPDATE safely (sending SLEEP_DISABLE 0x009A first per A4 silicon note).

        Returns True if CONFIG_UPDATE was newly entered by this call, False if already active.
        """
        self.require_write_mode("SET_CFGUPDATE")
        batt = self.read_battery_status()
        if batt.flags.get("SEC1:SEC0") == SecurityState.SEALED.value:
            raise SafetyLockError(
                "Cannot enter CONFIG_UPDATE while device is SEALED; UNSEAL or FULLACCESS required"
            )
        if batt.flags.get("CFGUPDATE"):
            return False

        # Recommended pre-step from BQStudio DISASM for A4 silicon
        if batt.flags.get("SLEEP_EN") or batt.flags.get("SLEEP"):
            self.subcommands.execute_action(0x009A, wait_for_ready=True, delay_ms=2)

        self.subcommands.execute_action(
            0x0090, confirm_hazardous=True, wait_for_ready=False, delay_ms=2
        )
        deadline = time.monotonic() + timeout_s
        while True:
            if self.data_memory.is_in_config_update():
                audit_logger.info("Entered CONFIG_UPDATE mode")
                return True
            if time.monotonic() >= deadline:
                raise ConfigUpdateError("Timed out waiting for BatteryStatus[CFGUPDATE]=1")
            time.sleep(0.01)

    def exit_config_update(self, *, timeout_s: float = 1.5) -> None:
        """Exit CONFIG_UPDATE (0x0092) and poll until BatteryStatus[CFGUPDATE] clears."""
        self.subcommands.execute_action(0x0092, wait_for_ready=False, delay_ms=2)
        deadline = time.monotonic() + timeout_s
        while True:
            if not self.data_memory.is_in_config_update():
                self.invalidate_cached_units()
                audit_logger.info("Exited CONFIG_UPDATE mode")
                return
            if time.monotonic() >= deadline:
                raise ConfigUpdateError("Timed out waiting for BatteryStatus[CFGUPDATE]=0")
            time.sleep(0.02)

    @contextmanager
    def config_update(self) -> Iterator[None]:
        """Context manager guaranteeing clean EXIT_CFGUPDATE even on errors."""
        entered = self.enter_config_update()
        try:
            yield
        finally:
            if entered:
                try:
                    self.exit_config_update()
                except Exception as exc:
                    logger.error("Failed to exit CONFIG_UPDATE cleanly: %s", exc)
                    raise

    def reset_device(self, *, confirm_hazardous: bool = False) -> None:
        """Issue 0x0012 RESET (RAM DM values reload from OTP/ROM)."""
        self.require_write_mode("RESET")
        self.subcommands.execute_action(
            0x0012, confirm_hazardous=confirm_hazardous, wait_for_ready=False
        )
        self.invalidate_cached_units()
        audit_logger.warning("Executed BQ76952 RESET (0x0012)")

    def enter_sleep(self) -> None:
        """Enable SLEEP mode via 0x0099 SLEEP_ENABLE."""
        self.require_write_mode("SLEEP_ENABLE")
        self.subcommands.execute_action(0x0099)
        audit_logger.info("Enabled SLEEP mode (0x0099)")

    def exit_sleep(self) -> None:
        """Disable SLEEP mode via 0x009A SLEEP_DISABLE."""
        self.require_write_mode("SLEEP_DISABLE")
        self.subcommands.execute_action(0x009A)
        audit_logger.info("Disabled SLEEP mode (0x009A)")

    def enter_deepsleep(self, *, confirm_hazardous: bool = False) -> None:
        """Issue 0x000F DEEPSLEEP."""
        self.require_write_mode("DEEPSLEEP")
        self.subcommands.execute_action(0x000F, confirm_hazardous=confirm_hazardous)
        audit_logger.warning("Entered DEEPSLEEP mode (0x000F)")

    def exit_deepsleep(self) -> None:
        """Issue 0x000E EXIT_DEEPSLEEP."""
        self.require_write_mode("EXIT_DEEPSLEEP")
        self.subcommands.execute_action(0x000E)
        audit_logger.info("Exited DEEPSLEEP mode (0x000E)")

    def shutdown(self, *, confirm_hazardous: bool = False) -> None:
        """Issue 0x0010 SHUTDOWN command."""
        self.require_write_mode("SHUTDOWN")
        self.subcommands.execute_action(
            0x0010, confirm_hazardous=confirm_hazardous, wait_for_ready=False
        )
        audit_logger.warning("Executed SHUTDOWN command (0x0010)")

    def check_otp_write_readiness(self) -> DecodedRegister:
        """Execute 0x00A0 OTP_WR_CHECK inside CONFIG_UPDATE and decode result bits."""
        if not self.data_memory.is_in_config_update():
            raise ConfigUpdateError("OTP_WR_CHECK requires CONFIG_UPDATE mode")
        payload = self.subcommands.execute_read(0x00A0)
        raw = payload[0]
        return self.registers.decode_value(
            "0x00A0_0x00A1_OTPResult",
            raw,
            name="OTP_WR_CHECK",
            address=0x00A0,
        )

    def write_otp(
        self,
        *,
        confirm_hazardous: bool = False,
        confirm_irreversible_otp: bool = False,
    ) -> DecodedRegister:
        """Program OTP memory (0x00A1) with strict FULLACCESS + CONFIG_UPDATE + precheck gates."""
        self.require_write_mode("OTP_WRITE")
        if not (confirm_hazardous and confirm_irreversible_otp):
            raise SafetyLockError(
                "OTP programming is PERMANENT and irreversible; both confirm_hazardous=True "
                "and confirm_irreversible_otp=True are required."
            )
        state = self.read_state_snapshot()
        if state.security_state != SecurityState.FULLACCESS:
            raise SafetyLockError(
                f"OTP_WRITE requires FULLACCESS security state, current state={state.security_state.value}"
            )
        if not state.in_config_update:
            raise ConfigUpdateError("OTP_WRITE must be executed inside CONFIG_UPDATE mode")

        precheck = self.check_otp_write_readiness()
        if not precheck.flags.get("OK", False):
            raise SafetyLockError(
                f"OTP_WR_CHECK blocked OTP programming: raw={precheck.hex_value}, active={precheck.active_flags}"
            )

        payload = self.subcommands.execute_read(0x00A1)
        result = self.registers.decode_value(
            "0x00A0_0x00A1_OTPResult",
            payload[0],
            name="OTP_WRITE",
            address=0x00A1,
        )
        audit_logger.critical(
            "OTP_WRITE executed: raw=%s active=%s", result.hex_value, result.active_flags
        )
        return result
