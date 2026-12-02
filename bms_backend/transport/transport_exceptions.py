"""Transport exceptions re-exported from bms_backend.exceptions."""

from bms_backend.exceptions import (
    BMSTransportError,
    ConfigUpdateError,
    I2CCRCError,
    I2CNackError,
    I2CTimeoutError,
    MACChecksumError,
    MACProtocolError,
    MACTimeoutError,
    SafetyLockError,
    TransportClosedError,
    VerificationError,
)

__all__ = [
    "BMSTransportError",
    "ConfigUpdateError",
    "I2CCRCError",
    "I2CNackError",
    "I2CTimeoutError",
    "MACChecksumError",
    "MACProtocolError",
    "MACTimeoutError",
    "SafetyLockError",
    "TransportClosedError",
    "VerificationError",
]
