"""Abstract I2C transport interface, retry policy, and transaction telemetry."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Optional


@dataclass(frozen=True)
class RetryPolicy:
    """Retry configuration strictly scoped to idempotent reads."""

    max_read_retries: int = 2
    base_delay_s: float = 0.005
    backoff_factor: float = 2.0
    retry_non_idempotent_writes: bool = False  # Must remain False for safety


@dataclass
class TransportStats:
    """Runtime statistics collected by an I2C transport instance."""

    reads: int = 0
    writes: int = 0
    retries: int = 0
    crc_errors: int = 0
    nacks: int = 0
    timeouts: int = 0
    last_error: Optional[str] = field(default=None)


class BaseI2CTransport(ABC):
    """Abstract base class for hardware and mock BQ76952 I2C transports."""

    @property
    @abstractmethod
    def address(self) -> int:
        """7-bit I2C device address (e.g., 0x08)."""

    @property
    @abstractmethod
    def crc_enabled(self) -> bool:
        """Whether wire-level CRC-8 (0x07 poly) framing is active."""

    @property
    @abstractmethod
    def is_open(self) -> bool:
        """Whether the underlying bus handle is open."""

    @abstractmethod
    def open(self) -> None:
        """Open the I2C transport."""

    @abstractmethod
    def close(self) -> None:
        """Close the I2C transport."""

    @abstractmethod
    def set_crc_enabled(self, enabled: bool) -> None:
        """Switch wire-level CRC-8 mode."""

    @abstractmethod
    def read_register(self, reg: int, length: int, *, idempotent: bool = True) -> bytes:
        """Read ``length`` bytes starting at register ``reg`` using Repeated Start."""

    @abstractmethod
    def write_register(self, reg: int, data: bytes, *, idempotent: bool = False) -> None:
        """Write ``data`` bytes starting at register ``reg``."""

    @abstractmethod
    def get_stats(self) -> TransportStats:
        """Return cumulative transaction statistics."""

    def __enter__(self) -> "BaseI2CTransport":
        self.open()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        self.close()
