"""Native Linux /dev/i2c-* hardware transport using smbus2 i2c_rdwr Repeated Start."""

from __future__ import annotations

import errno
import importlib
import logging
import platform
import threading
import time
from pathlib import Path
from typing import Any, Optional

from bms_backend.protocol.crc import (
    build_crc_write_payload,
    verify_and_strip_crc_read_payload,
)
from bms_backend.transport.base import BaseI2CTransport, RetryPolicy, TransportStats
from bms_backend.exceptions import (
    BMSTransportError,
    I2CCRCError,
    I2CNackError,
    I2CTimeoutError,
    TransportClosedError,
)
from bms_backend.utilities.logging_setup import COMM_LOGGER_NAME

logger = logging.getLogger(COMM_LOGGER_NAME)


class I2CTransport(BaseI2CTransport):
    """Thread-safe Linux hardware I2C transport backed by ``smbus2.i2c_rdwr``.

    Implements TI BQ76952 Repeated-Start register reads and writes with optional
    wire-level CRC-8 (polynomial 0x07) verification. All operations are strictly
    serialized under an ``RLock`` so concurrent FastAPI requests and background
    pollers cannot interleave MAC or register transactions.
    """

    def __init__(
        self,
        bus: int = 1,
        address: int = 0x08,
        *,
        crc_enabled: bool = False,
        retry_policy: Optional[RetryPolicy] = None,
        smbus_module: Optional[Any] = None,
        validate_linux_dev: bool = True,
    ) -> None:
        if not (0x03 <= address <= 0x77):
            raise ValueError(f"7-bit I2C address out of range: 0x{address:02X}")
        if bus < 0:
            raise ValueError(f"I2C bus number must be >= 0, got {bus}")

        self._bus_num = bus
        self._address = address
        self._crc_enabled = crc_enabled
        self._retry_policy = retry_policy or RetryPolicy()
        self._injected_smbus = smbus_module
        self._validate_linux_dev = validate_linux_dev

        self._smbus_mod: Optional[Any] = smbus_module
        self._bus_handle: Optional[Any] = None
        self._lock = threading.RLock()
        self._stats = TransportStats()

    @property
    def bus_num(self) -> int:
        return self._bus_num

    @property
    def address(self) -> int:
        return self._address

    @property
    def crc_enabled(self) -> bool:
        with self._lock:
            return self._crc_enabled

    @property
    def is_open(self) -> bool:
        with self._lock:
            return self._bus_handle is not None

    def set_crc_enabled(self, enabled: bool) -> None:
        with self._lock:
            self._crc_enabled = bool(enabled)

    def open(self) -> None:
        with self._lock:
            if self._bus_handle is not None:
                return

            if self._smbus_mod is None:
                if self._validate_linux_dev and platform.system().lower() != "linux":
                    raise BMSTransportError(
                        f"Native hardware /dev/i2c-{self._bus_num} is only supported on Linux "
                        "(e.g. Raspberry Pi OS); use MockI2CTransport or --mock on this host.",
                        address=self._address,
                    )
                if self._validate_linux_dev:
                    dev_path = Path(f"/dev/i2c-{self._bus_num}")
                    if not dev_path.exists():
                        raise BMSTransportError(
                            f"I2C device node {dev_path} not found. Verify Raspberry Pi "
                            "dtparam=i2c_arm=on and i2c-dev module.",
                            address=self._address,
                        )
                try:
                    self._smbus_mod = importlib.import_module("smbus2")
                except ImportError as exc:
                    raise BMSTransportError(
                        "smbus2 package is required for hardware I2C access (pip install smbus2)",
                        address=self._address,
                        cause=exc,
                    ) from exc

            try:
                self._bus_handle = self._smbus_mod.SMBus(self._bus_num)
            except OSError as exc:
                self._stats.last_error = str(exc)
                raise BMSTransportError(
                    f"Failed to open /dev/i2c-{self._bus_num} (check user group 'i2c' and permissions): {exc}",
                    address=self._address,
                    cause=exc,
                ) from exc

            logger.info(
                "Opened I2CTransport on /dev/i2c-%d addr=0x%02X crc=%s",
                self._bus_num,
                self._address,
                self._crc_enabled,
            )

    def close(self) -> None:
        with self._lock:
            if self._bus_handle is not None:
                try:
                    self._bus_handle.close()
                finally:
                    self._bus_handle = None

    def get_stats(self) -> TransportStats:
        with self._lock:
            return TransportStats(
                reads=self._stats.reads,
                writes=self._stats.writes,
                retries=self._stats.retries,
                crc_errors=self._stats.crc_errors,
                nacks=self._stats.nacks,
                timeouts=self._stats.timeouts,
                last_error=self._stats.last_error,
            )

    def read_register(self, reg: int, length: int, *, idempotent: bool = True) -> bytes:
        self._validate_reg_args(reg, length)
        max_attempts = (
            1 + self._retry_policy.max_read_retries if idempotent else 1
        )
        last_exc: Optional[BMSTransportError] = None

        for attempt in range(1, max_attempts + 1):
            try:
                with self._lock:
                    self._ensure_open()
                    wire_len = length * 2 if self._crc_enabled else length
                    write_msg = self._smbus_mod.i2c_msg.write(self._address, [reg & 0xFF])
                    read_msg = self._smbus_mod.i2c_msg.read(self._address, wire_len)
                    self._bus_handle.i2c_rdwr(write_msg, read_msg)
                    raw_wire = bytes(read_msg)
                    self._stats.reads += 1

                    if self._crc_enabled:
                        data = verify_and_strip_crc_read_payload(
                            self._address, reg, raw_wire, length
                        )
                    else:
                        data = raw_wire

                    if len(data) != length:
                        raise BMSTransportError(
                            f"Short I2C read at 0x{reg:02X}: expected {length} bytes, got {len(data)}",
                            address=self._address,
                            register=reg,
                            attempt=attempt,
                        )
                    return data
            except I2CCRCError as exc:
                self._stats.crc_errors += 1
                self._stats.last_error = str(exc)
                last_exc = exc
            except OSError as exc:
                mapped = self._classify_os_error(exc, reg=reg, attempt=attempt)
                self._stats.last_error = str(mapped)
                last_exc = mapped
            except BMSTransportError as exc:
                self._stats.last_error = str(exc)
                last_exc = exc

            if attempt < max_attempts:
                self._stats.retries += 1
                delay = self._retry_policy.base_delay_s * (
                    self._retry_policy.backoff_factor ** (attempt - 1)
                )
                logger.warning(
                    "Retrying idempotent read reg=0x%02X attempt=%d/%d after %.4fs (%s)",
                    reg,
                    attempt,
                    max_attempts,
                    delay,
                    last_exc,
                )
                time.sleep(delay)

        assert last_exc is not None
        raise last_exc

    def write_register(
        self, reg: int, data: bytes, *, idempotent: bool = False
    ) -> None:
        self._validate_reg_args(reg, max(1, len(data)))
        _ = idempotent  # Non-idempotent writes are never silently retried.

        with self._lock:
            self._ensure_open()
            if self._crc_enabled:
                frame = build_crc_write_payload(self._address, reg, data)
            else:
                frame = bytes([reg & 0xFF]) + bytes(data)

            try:
                write_msg = self._smbus_mod.i2c_msg.write(self._address, list(frame))
                self._bus_handle.i2c_rdwr(write_msg)
                self._stats.writes += 1
            except OSError as exc:
                mapped = self._classify_os_error(exc, reg=reg, attempt=1)
                self._stats.last_error = str(mapped)
                raise mapped from exc

    def _ensure_open(self) -> None:
        if self._bus_handle is None or self._smbus_mod is None:
            raise TransportClosedError(
                "I2CTransport is not open", address=self._address
            )

    def _validate_reg_args(self, reg: int, length: int) -> None:
        if not (0x00 <= reg <= 0xFF):
            raise ValueError(f"Register address out of range 0x00..0xFF: 0x{reg:02X}")
        if length < 1:
            raise ValueError(f"Transaction length must be >= 1 byte, got {length}")

    def _classify_os_error(
        self, exc: OSError, *, reg: int, attempt: int
    ) -> BMSTransportError:
        err_no = getattr(exc, "errno", None)
        if err_no in {errno.ETIMEDOUT}:
            self._stats.timeouts += 1
            return I2CTimeoutError(
                f"I2C timeout at reg 0x{reg:02X}: {exc}",
                address=self._address,
                register=reg,
                attempt=attempt,
                cause=exc,
            )
        if err_no in {errno.ENXIO, getattr(errno, "EREMOTEIO", 121), errno.EIO}:
            self._stats.nacks += 1
            return I2CNackError(
                f"I2C NACK/bus error at reg 0x{reg:02X} addr 0x{self._address:02X}: {exc}",
                address=self._address,
                register=reg,
                attempt=attempt,
                cause=exc,
            )
        return BMSTransportError(
            f"I2C OS error at reg 0x{reg:02X}: {exc}",
            address=self._address,
            register=reg,
            attempt=attempt,
            cause=exc,
        )
