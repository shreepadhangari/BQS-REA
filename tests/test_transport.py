"""Unit tests for I2CTransport framing, retries, safety, and MockI2CTransport faults."""

from __future__ import annotations

import errno

import pytest

from bms_backend.exceptions import (
    BMSTransportError,
    I2CCRCError,
    I2CNackError,
    I2CTimeoutError,
    TransportClosedError,
)
from bms_backend.protocol.crc import build_crc_write_payload, crc8_compute
from bms_backend.transport import (
    I2CTransport,
    MockFaultConfig,
    MockI2CTransport,
    RetryPolicy,
)


class _FakeMsg:
    def __init__(self, addr: int, data: bytes) -> None:
        self.addr = addr
        self._data = bytes(data)

    def __bytes__(self) -> bytes:
        return self._data


class _FakeSMBusMod:
    def __init__(self, *, fail_first_reads: int = 0, fail_writes: int = 0) -> None:
        self.fail_first_reads = fail_first_reads
        self.fail_writes = fail_writes
        self.calls: list[tuple[str, ...]] = []
        self.last_written: bytes = b""

    class i2c_msg:
        @staticmethod
        def write(addr: int, data: list[int]) -> _FakeMsg:
            return _FakeMsg(addr, bytes(data))

        @staticmethod
        def read(addr: int, count: int) -> _FakeMsg:
            return _FakeMsg(addr, bytes(count))

    def SMBus(self, bus: int):
        outer = self

        class _Bus:
            def i2c_rdwr(self, *msgs):
                if len(msgs) == 2:
                    w_msg, r_msg = msgs
                    outer.calls.append(("rdwr_read", hex(w_msg._data[0]), str(len(r_msg._data))))
                    if outer.fail_first_reads > 0:
                        outer.fail_first_reads -= 1
                        raise OSError(errno.ENXIO, "Simulated transient NACK")
                    reg = w_msg._data[0]
                    # Populate valid 2-byte response or CRC response depending on length
                    if len(r_msg._data) == 4:
                        d0, d1 = 0x34, 0x12
                        c0 = crc8_compute([0x10, reg, 0x11, d0])
                        c1 = crc8_compute([d1])
                        r_msg._data = bytes([d0, c0, d1, c1])
                    else:
                        r_msg._data = bytes([0x34, 0x12][: len(r_msg._data)])
                else:
                    w_msg = msgs[0]
                    outer.last_written = w_msg._data
                    outer.calls.append(("rdwr_write", w_msg._data.hex()))
                    if outer.fail_writes > 0:
                        outer.fail_writes -= 1
                        raise OSError(errno.ENXIO, "Write NACK")

            def close(self):
                outer.calls.append(("close",))

        return _Bus()


def test_i2c_transport_repeated_start_and_idempotent_retry():
    fake = _FakeSMBusMod(fail_first_reads=2)
    transport = I2CTransport(
        bus=1,
        address=0x08,
        crc_enabled=True,
        retry_policy=RetryPolicy(max_read_retries=2, base_delay_s=0.0),
        smbus_module=fake,
        validate_linux_dev=False,
    )
    transport.open()
    val = transport.read_register(0x14, 2, idempotent=True)
    assert val == bytes([0x34, 0x12])
    stats = transport.get_stats()
    assert stats.retries == 2
    assert stats.nacks == 2
    assert stats.reads == 1

    # Write with CRC builds expected frame
    transport.write_register(0x3E, bytes([0x01, 0x00]))
    assert fake.last_written == build_crc_write_payload(0x08, 0x3E, bytes([0x01, 0x00]))
    transport.close()


def test_i2c_transport_never_retries_non_idempotent_write():
    fake = _FakeSMBusMod(fail_writes=2)
    transport = I2CTransport(
        bus=1,
        address=0x08,
        retry_policy=RetryPolicy(max_read_retries=3, base_delay_s=0.0),
        smbus_module=fake,
        validate_linux_dev=False,
    )
    transport.open()
    with pytest.raises(I2CNackError):
        transport.write_register(0x3E, bytes([0x22, 0x00]), idempotent=False)
    assert len([c for c in fake.calls if c[0] == "rdwr_write"]) == 1


def test_i2c_transport_rejects_closed_state_and_non_linux_hardware():
    transport = I2CTransport(bus=1, address=0x08, validate_linux_dev=True)
    with pytest.raises(TransportClosedError):
        MockI2CTransport().read_register(0x14, 2)
    # On Windows test host, validate_linux_dev=True fails loudly (no silent mock fallback)
    if not transport.is_open:
        with pytest.raises(BMSTransportError):
            transport.open()


def test_mock_transport_fault_injections_and_quirks(crc_transport: MockI2CTransport):
    crc_transport.faults.crc_corrupt_next_reads = 1
    with pytest.raises(I2CCRCError):
        crc_transport.read_register(0x14, 2)
    # Subsequent read recovers cleanly
    assert len(crc_transport.read_register(0x14, 2)) == 2

    crc_transport.faults.timeout_next_reads = 1
    with pytest.raises(I2CTimeoutError):
        crc_transport.read_register(0x14, 2)

    # Control Status 0x00 write -> 0xFFA5 echo quirk
    crc_transport.write_register(0x00, bytes([0x01, 0x00]))
    assert int.from_bytes(crc_transport.read_register(0x00, 2), "little") == 0xFFA5
    assert int.from_bytes(crc_transport.read_register(0x00, 2), "little") != 0xFFA5
