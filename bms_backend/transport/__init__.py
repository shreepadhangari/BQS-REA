"""I2C transport abstractions, hardware Linux driver, and stateful mock simulator."""

from bms_backend.transport.base import BaseI2CTransport, RetryPolicy, TransportStats
from bms_backend.transport.i2c_transport import I2CTransport
from bms_backend.transport.mock_transport import (
    MockDeviceState,
    MockFaultConfig,
    MockI2CTransport,
)
from bms_backend.transport.transport_exceptions import (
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
    "BaseI2CTransport",
    "ConfigUpdateError",
    "I2CCRCError",
    "I2CNackError",
    "I2CTimeoutError",
    "I2CTransport",
    "MACChecksumError",
    "MACProtocolError",
    "MACTimeoutError",
    "MockDeviceState",
    "MockFaultConfig",
    "MockI2CTransport",
    "RetryPolicy",
    "SafetyLockError",
    "TransportClosedError",
    "TransportStats",
    "VerificationError",
]
