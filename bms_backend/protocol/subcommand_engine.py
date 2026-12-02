"""MAC subcommand engine (0x3E..0x61) for BQ76952 control and diagnostics."""

from __future__ import annotations

import logging
import struct
import time
from typing import Optional

from bms_backend.protocol.checksum import (
    MAC_CHECKSUM_REG,
    MAC_CMD_LO_REG,
    MAC_FULL_BLOCK_SIZE,
    compute_mac_checksum,
    compute_mac_length,
    parse_and_verify_mac_frame,
)
from bms_backend.transport.base import BaseI2CTransport
from bms_backend.exceptions import (
    MACProtocolError,
    MACTimeoutError,
    SafetyLockError,
)
from bms_backend.utilities.logging_setup import COMM_LOGGER_NAME
from bms_backend.utilities.spec_loader import DeviceSpec, SubcommandSpec, load_device_spec

logger = logging.getLogger(COMM_LOGGER_NAME)

# Subcommands after which the chip resets, sleeps/shuts down, or changes I2C framing
_NON_POLLABLE_TERMINATING_CMDS = {
    0x0010,  # SHUTDOWN
    0x0012,  # RESET
    0x29BC,  # SWAP_COMM_MODE
    0x29E7,  # SWAP_TO_I2C
    0x7C35,  # SWAP_TO_SPI
    0x7C40,  # SWAP_TO_HDQ
}


class SubcommandEngine:
    """Implements BQ76952 0x3E..0x61 MAC command, payload, polling, and checksum framing."""

    def __init__(
        self,
        transport: BaseI2CTransport,
        spec: Optional[DeviceSpec] = None,
        *,
        poll_timeout_s: float = 0.15,
        poll_interval_s: float = 0.002,
    ) -> None:
        self._transport = transport
        self._spec = spec or load_device_spec()
        self._poll_timeout_s = poll_timeout_s
        self._poll_interval_s = poll_interval_s

    @property
    def spec(self) -> DeviceSpec:
        return self._spec

    def execute_read(
        self,
        name_or_code: str | int,
        *,
        delay_ms: Optional[int] = None,
    ) -> bytes:
        """Execute a MAC subcommand that returns response payload in 0x40..0x5F."""
        sub = self._spec.get_subcommand(name_or_code)
        if sub.mode == "action":
            raise MACProtocolError(
                f"Subcommand '{sub.name}' (0x{sub.code:04X}) is action-only",
                register=MAC_CMD_LO_REG,
            )

        wait_ms = sub.delay_ms if delay_ms is None else delay_ms
        cmd_lo = sub.code & 0xFF
        cmd_hi = (sub.code >> 8) & 0xFF
        self._transport.write_register(MAC_CMD_LO_REG, bytes([cmd_lo, cmd_hi]), idempotent=False)

        if wait_ms > 0:
            time.sleep(wait_ms / 1000.0)

        self._poll_mac_ready(sub.code)
        full_frame = self._transport.read_register(
            MAC_CMD_LO_REG, MAC_FULL_BLOCK_SIZE, idempotent=True
        )
        return parse_and_verify_mac_frame(sub.code, full_frame)

    def execute_action(
        self,
        name_or_code: str | int,
        *,
        confirm_hazardous: bool = False,
        wait_for_ready: bool = True,
        delay_ms: Optional[int] = None,
    ) -> None:
        """Execute an action-only or trigger subcommand."""
        sub = self._spec.get_subcommand(name_or_code)
        if sub.hazardous and not confirm_hazardous:
            raise SafetyLockError(
                f"Hazardous subcommand '{sub.name}' (0x{sub.code:04X}) requires explicit confirm_hazardous=True",
                register=MAC_CMD_LO_REG,
            )

        wait_ms = sub.delay_ms if delay_ms is None else delay_ms
        cmd_lo = sub.code & 0xFF
        cmd_hi = (sub.code >> 8) & 0xFF
        self._transport.write_register(MAC_CMD_LO_REG, bytes([cmd_lo, cmd_hi]), idempotent=False)

        if wait_ms > 0:
            time.sleep(wait_ms / 1000.0)

        if wait_for_ready and sub.code not in _NON_POLLABLE_TERMINATING_CMDS:
            self._poll_mac_ready(sub.code)

    def execute_write(
        self,
        name_or_code: str | int,
        payload: bytes,
        *,
        confirm_hazardous: bool = False,
        delay_ms: Optional[int] = None,
    ) -> None:
        """Execute a MAC subcommand with written data payload + 0x60 checksum + 0x61 length."""
        sub = self._spec.get_subcommand(name_or_code)
        if sub.mode not in {"read_write", "write"}:
            raise MACProtocolError(
                f"Subcommand '{sub.name}' (0x{sub.code:04X}) does not accept payload writes",
                register=MAC_CMD_LO_REG,
            )
        if sub.hazardous and not confirm_hazardous:
            raise SafetyLockError(
                f"Hazardous subcommand '{sub.name}' (0x{sub.code:04X}) requires confirm_hazardous=True",
                register=MAC_CMD_LO_REG,
            )

        wait_ms = sub.delay_ms if delay_ms is None else delay_ms
        self.write_mac_block(sub.code, payload)

        if wait_ms > 0:
            time.sleep(wait_ms / 1000.0)

        if sub.code not in _NON_POLLABLE_TERMINATING_CMDS:
            self._poll_mac_ready(sub.code)

    def read_mac_block(self, address: int, *, delay_ms: int = 2) -> bytes:
        """Low-level MAC read for 0x9000..0x9FFF Data Memory addresses or raw subcommands."""
        cmd_lo = address & 0xFF
        cmd_hi = (address >> 8) & 0xFF
        self._transport.write_register(MAC_CMD_LO_REG, bytes([cmd_lo, cmd_hi]), idempotent=False)
        if delay_ms > 0:
            time.sleep(delay_ms / 1000.0)
        self._poll_mac_ready(address)
        frame = self._transport.read_register(MAC_CMD_LO_REG, MAC_FULL_BLOCK_SIZE, idempotent=True)
        return parse_and_verify_mac_frame(address, frame)

    def write_mac_block(self, address: int, payload: bytes) -> None:
        """Low-level MAC block write [cmd_lo, cmd_hi, *payload] + [chk, 4+len]."""
        total_len = compute_mac_length(len(payload))
        cmd_lo = address & 0xFF
        cmd_hi = (address >> 8) & 0xFF
        chk = compute_mac_checksum(cmd_lo, cmd_hi, payload)

        self._transport.write_register(
            MAC_CMD_LO_REG,
            bytes([cmd_lo, cmd_hi]) + bytes(payload),
            idempotent=False,
        )
        self._transport.write_register(
            MAC_CHECKSUM_REG,
            bytes([chk, total_len]),
            idempotent=False,
        )

    def _poll_mac_ready(self, expected_cmd: int) -> None:
        deadline = time.monotonic() + self._poll_timeout_s
        last_echo = None
        while True:
            echo_bytes = self._transport.read_register(MAC_CMD_LO_REG, 2, idempotent=True)
            echo_val = echo_bytes[0] | (echo_bytes[1] << 8)
            last_echo = echo_val
            if echo_val == (expected_cmd & 0xFFFF):
                return
            if echo_val != 0xFFFF:
                # Some subcommands still take 1 poll step; if neither busy nor matching after wait, fail
                if time.monotonic() >= deadline:
                    raise MACProtocolError(
                        f"MAC echo mismatch for 0x{expected_cmd:04X}: got 0x{echo_val:04X}",
                        register=MAC_CMD_LO_REG,
                    )
            if time.monotonic() >= deadline:
                raise MACTimeoutError(
                    f"Timed out waiting for MAC subcommand 0x{expected_cmd:04X} completion "
                    f"(last echo 0x{last_echo:04X})",
                    register=MAC_CMD_LO_REG,
                )
            time.sleep(self._poll_interval_s)

    def decode_fw_version(self, payload: bytes) -> dict[str, str | int]:
        """Decode 6-byte big-endian FW_VERSION payload."""
        if len(payload) < 6:
            raise MACProtocolError(f"FW_VERSION payload too short: {len(payload)} bytes")
        dev_num, fw_ver, build_bcd = struct.unpack(">HHH", payload[:6])
        return {
            "device_number_hex": f"0x{dev_num:04X}",
            "fw_version_hex": f"0x{fw_ver:04X}",
            "fw_version": f"{(fw_ver >> 8) & 0xFF}.{fw_ver & 0xFF:02X}",
            "build_bcd": f"{build_bcd:04X}",
        }
