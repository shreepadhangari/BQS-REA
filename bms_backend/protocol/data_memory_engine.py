"""Data Memory parameter engine (0x9000..0x9FFF) over MAC 0x3E..0x61."""

from __future__ import annotations

import logging
import time
from typing import Optional

from bms_backend.protocol.checksum import MAC_BUFFER_MAX_BYTES
from bms_backend.protocol.codecs import (
    decode_physical_value,
    decode_raw_value,
    encode_physical_value,
    validate_dm_bounds,
)
from bms_backend.protocol.command_engine import CommandEngine
from bms_backend.protocol.subcommand_engine import SubcommandEngine
from bms_backend.exceptions import (
    ConfigUpdateError,
    SafetyLockError,
    VerificationError,
)
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME
from bms_backend.utilities.spec_loader import DataMemoryParamSpec, DeviceSpec, load_device_spec

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


class DataMemoryEngine:
    """Safely reads and writes BQ76952 Data Memory blocks and typed parameters."""

    def __init__(
        self,
        command_engine: CommandEngine,
        subcommand_engine: SubcommandEngine,
        spec: Optional[DeviceSpec] = None,
        *,
        enforce_bounds: bool = True,
    ) -> None:
        self._cmd = command_engine
        self._sub = subcommand_engine
        self._spec = spec or command_engine.spec or load_device_spec()
        self._enforce_bounds = enforce_bounds

    @property
    def spec(self) -> DeviceSpec:
        return self._spec

    def is_in_config_update(self) -> bool:
        """Return True if Battery Status bit 0 (CFGUPDATE) is asserted."""
        batt_status = int(self._cmd.read_raw_value(0x12))
        return bool(batt_status & 0x0001)

    def read_block(self, start_address: int, length: int) -> bytes:
        """Read an arbitrary number of contiguous Data Memory bytes in 32-byte MAC chunks."""
        if length < 1:
            raise ValueError(f"DM read length must be >= 1, got {length}")
        out = bytearray()
        offset = 0
        while offset < length:
            addr = start_address + offset
            block = self._sub.read_mac_block(addr, delay_ms=2)
            take = min(length - offset, len(block), MAC_BUFFER_MAX_BYTES)
            out.extend(block[:take])
            offset += take
        return bytes(out)

    def write_block(
        self,
        start_address: int,
        data: bytes,
        *,
        verify: bool = True,
        require_cfgupdate: bool = True,
    ) -> None:
        """Write raw bytes to Data Memory in <=32 byte chunks with optional readback verify."""
        if require_cfgupdate and not self.is_in_config_update():
            raise ConfigUpdateError(
                f"Cannot write Data Memory at 0x{start_address:04X}: device is not in CONFIG_UPDATE mode"
            )

        offset = 0
        while offset < len(data):
            addr = start_address + offset
            chunk = data[offset : offset + MAC_BUFFER_MAX_BYTES]
            self._sub.write_mac_block(addr, chunk)
            time.sleep(0.002)
            if verify:
                readback = self.read_block(addr, len(chunk))
                if readback != chunk:
                    raise VerificationError(
                        f"Data Memory readback verification failed at 0x{addr:04X}: "
                        f"wrote {chunk.hex()}, read {readback.hex()}"
                    )
            offset += len(chunk)

    def read_param_raw(
        self,
        identifier: str | int,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
    ) -> tuple[DataMemoryParamSpec, int | float | bytes]:
        """Read unscaled decoded value of a Data Memory parameter."""
        param = self._spec.get_dm_param(identifier, param_class=param_class, subclass=subclass)
        raw_bytes = self.read_block(param.address, param.width_bytes)
        val = decode_raw_value(raw_bytes, param.data_type, endianness=param.endianness)
        return param, val

    def read_param(
        self,
        identifier: str | int,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
    ) -> tuple[DataMemoryParamSpec, int | float | bytes]:
        """Read physical engineering value of a Data Memory parameter."""
        param = self._spec.get_dm_param(identifier, param_class=param_class, subclass=subclass)
        raw_bytes = self.read_block(param.address, param.width_bytes)
        val = decode_physical_value(
            raw_bytes,
            param.data_type,
            endianness=param.endianness,
            scale=param.scale,
            offset=param.offset,
        )
        return param, val

    def write_param(
        self,
        identifier: str | int,
        value: int | float,
        *,
        param_class: Optional[str] = None,
        subclass: Optional[str] = None,
        verify: bool = True,
        force_bounds_override: bool = False,
    ) -> DataMemoryParamSpec:
        """Encode, validate bounds, write, and verify a Data Memory parameter."""
        param = self._spec.get_dm_param(identifier, param_class=param_class, subclass=subclass)
        if not param.writable:
            raise SafetyLockError(
                f"Data Memory parameter '{param.name}' (0x{param.address:04X}) is read-only"
            )
        if self._enforce_bounds and not force_bounds_override:
            validate_dm_bounds(value, param)

        encoded = encode_physical_value(
            value,
            param.data_type,
            param.width_bytes,
            endianness=param.endianness,
            scale=param.scale,
            offset=param.offset,
        )
        self.write_block(
            param.address,
            encoded,
            verify=verify,
            require_cfgupdate=param.requires_cfgupdate,
        )
        audit_logger.info(
            "DM write param='%s' addr=0x%04X value=%s raw=%s verified=%s",
            param.name,
            param.address,
            value,
            encoded.hex(),
            verify,
        )
        return param
