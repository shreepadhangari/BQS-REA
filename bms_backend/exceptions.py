"""Canonical exception hierarchy for BQ76952 transport, protocol, and safety errors."""

from __future__ import annotations

from typing import Optional


class BMSTransportError(Exception):
    """Base exception for all BQ76952 transport and protocol failures."""

    def __init__(
        self,
        message: str,
        *,
        address: Optional[int] = None,
        register: Optional[int] = None,
        attempt: Optional[int] = None,
        cause: Optional[BaseException] = None,
    ) -> None:
        super().__init__(message)
        self.address = address
        self.register = register
        self.attempt = attempt
        self.cause = cause


class TransportClosedError(BMSTransportError):
    """Raised when an operation is attempted on a closed I2C transport."""


class I2CNackError(BMSTransportError):
    """Raised when the BQ76952 does not acknowledge an I2C address or byte."""


class I2CTimeoutError(BMSTransportError):
    """Raised when an I2C or clock-stretching transaction times out."""


class I2CCRCError(BMSTransportError):
    """Raised when wire-level I2C CRC-8 verification fails."""

    def __init__(
        self,
        message: str,
        *,
        expected_crc: Optional[int] = None,
        received_crc: Optional[int] = None,
        byte_index: Optional[int] = None,
        **kwargs,
    ) -> None:
        super().__init__(message, **kwargs)
        self.expected_crc = expected_crc
        self.received_crc = received_crc
        self.byte_index = byte_index


class MACProtocolError(BMSTransportError):
    """Raised when a MAC subcommand or Data Memory transaction violates framing."""


class MACTimeoutError(MACProtocolError):
    """Raised when polling 0x3E..0x3F for subcommand completion times out."""


class MACChecksumError(MACProtocolError):
    """Raised when MAC checksum 0x60 fails verification."""

    def __init__(
        self,
        message: str,
        *,
        expected_checksum: Optional[int] = None,
        received_checksum: Optional[int] = None,
        **kwargs,
    ) -> None:
        super().__init__(message, **kwargs)
        self.expected_checksum = expected_checksum
        self.received_checksum = received_checksum


class SafetyLockError(BMSTransportError):
    """Raised when a write, control action, or OTP operation violates safety gating."""


class ConfigUpdateError(BMSTransportError):
    """Raised when entering, operating within, or exiting CONFIG_UPDATE fails."""


class VerificationError(BMSTransportError):
    """Raised when post-write readback verification disagrees with written bytes."""
