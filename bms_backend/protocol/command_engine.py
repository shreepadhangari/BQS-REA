"""Direct I2C command engine for BQ76952 registers 0x00..0x7F."""

from __future__ import annotations

import logging
from typing import Optional

from bms_backend.protocol.codecs import (
    decode_physical_value,
    decode_raw_value,
    encode_physical_value,
    encode_raw_value,
)
from bms_backend.transport.base import BaseI2CTransport
from bms_backend.exceptions import SafetyLockError
from bms_backend.utilities.spec_loader import DeviceSpec, DirectCommandSpec, load_device_spec

logger = logging.getLogger(__name__)


class CommandEngine:
    """Executes typed direct I2C register reads and writes."""

    def __init__(
        self,
        transport: BaseI2CTransport,
        spec: Optional[DeviceSpec] = None,
    ) -> None:
        self._transport = transport
        self._spec = spec or load_device_spec()

    @property
    def spec(self) -> DeviceSpec:
        return self._spec

    def read_raw(self, name_or_addr: str | int) -> bytes:
        """Read raw bytes of a direct command register."""
        cmd = self._spec.get_direct_command(name_or_addr)
        return self._transport.read_register(cmd.address, cmd.width_bytes, idempotent=True)

    def read_raw_value(self, name_or_addr: str | int) -> int | float | bytes:
        """Read and decode raw unscaled register value."""
        cmd = self._spec.get_direct_command(name_or_addr)
        raw = self.read_raw(cmd.address)
        return decode_raw_value(raw, cmd.data_type, endianness=cmd.endianness)

    def read_physical(self, name_or_addr: str | int) -> tuple[DirectCommandSpec, int | float | bytes]:
        """Read and scale a direct command register into physical engineering units."""
        cmd = self._spec.get_direct_command(name_or_addr)
        raw = self._transport.read_register(cmd.address, cmd.width_bytes, idempotent=True)
        val = decode_physical_value(
            raw,
            cmd.data_type,
            endianness=cmd.endianness,
            scale=cmd.scale,
            offset=cmd.offset,
        )
        return cmd, val

    def read_block(self, start_reg: int, length: int) -> bytes:
        """Perform a burst direct read over contiguous registers (e.g. 0x14..0x3B)."""
        return self._transport.read_register(start_reg, length, idempotent=True)

    def write_raw(
        self,
        name_or_addr: str | int,
        raw_value: int | float | bytes,
        *,
        allow_control_status_quirk: bool = False,
    ) -> None:
        """Write raw value to a writable direct register."""
        cmd = self._spec.get_direct_command(name_or_addr)
        if "W" not in cmd.access.upper():
            raise SafetyLockError(
                f"Direct register '{cmd.name}' (0x{cmd.address:02X}) is read-only",
                register=cmd.address,
            )
        if cmd.address == 0x00 and not allow_control_status_quirk:
            raise SafetyLockError(
                "Writing 0x00 Control Status arms 0xFFA5 echo quirk; explicit override required",
                register=cmd.address,
            )
        payload = encode_raw_value(
            raw_value,
            cmd.data_type,
            cmd.width_bytes,
            endianness=cmd.endianness,
        )
        self._transport.write_register(cmd.address, payload, idempotent=False)

    def write_physical(self, name_or_addr: str | int, value: int | float | bytes) -> None:
        """Write physical/typed value to a writable direct register."""
        cmd = self._spec.get_direct_command(name_or_addr)
        if "W" not in cmd.access.upper():
            raise SafetyLockError(
                f"Direct register '{cmd.name}' (0x{cmd.address:02X}) is read-only",
                register=cmd.address,
            )
        payload = encode_physical_value(
            value,
            cmd.data_type,
            cmd.width_bytes,
            endianness=cmd.endianness,
            scale=cmd.scale,
            offset=cmd.offset,
        )
        self._transport.write_register(cmd.address, payload, idempotent=False)

    def clear_alarm_flags(self, mask: int) -> None:
        """Write-1-to-clear latched bits in Alarm Status (0x62)."""
        self.write_raw(0x62, mask & 0xFFFF)
