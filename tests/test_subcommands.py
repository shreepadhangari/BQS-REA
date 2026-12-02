"""Unit tests for BQ76952 MAC 0x3E..0x61 subcommand engine and safety gating."""

import struct
import pytest

from bms_backend.exceptions import MACChecksumError, MACTimeoutError, SafetyLockError
from bms_backend.protocol import SubcommandEngine, compute_mac_checksum, parse_and_verify_mac_frame
from bms_backend.transport import MockI2CTransport


def test_mac_checksum_and_frame_validation():
    payload = b"\x95\x76"
    chk = compute_mac_checksum(0x01, 0x00, payload)
    buf = bytearray(36)
    buf[0], buf[1] = 0x01, 0x00
    buf[2:4] = payload
    buf[34] = chk
    buf[35] = 6
    assert parse_and_verify_mac_frame(0x0001, bytes(buf)) == payload


def test_device_identification_and_fw_big_endian(crc_transport: MockI2CTransport):
    sub = SubcommandEngine(crc_transport)
    dev = int.from_bytes(sub.execute_read("DEVICE_NUMBER"), "little")
    hw = int.from_bytes(sub.execute_read(0x0003), "little")
    fw = sub.decode_fw_version(sub.execute_read("FW_VERSION"))

    assert dev == 0x7695
    assert hw == 0x00A4
    assert fw["fw_version"] == "0.36"
    assert fw["build_bcd"] == "0039"


def test_mac_busy_polling_and_checksum_error(mock_transport: MockI2CTransport):
    sub = SubcommandEngine(mock_transport, poll_timeout_s=0.05, poll_interval_s=0.001)

    # Busy 2 polls before completing -> succeeds cleanly
    mock_transport.faults.mac_busy_polls = 2
    assert int.from_bytes(sub.execute_read(0x0001), "little") == 0x7695

    # Stuck busy beyond timeout -> MACTimeoutError
    mock_transport.faults.mac_busy_polls = 100
    with pytest.raises(MACTimeoutError):
        sub.execute_read(0x0001)

    mock_transport.faults.mac_busy_polls = 0
    mock_transport.faults.mac_bad_checksum_once = True
    with pytest.raises(MACChecksumError):
        sub.execute_read(0x0001)


def test_subcommand_read_write_and_hazardous_gating(mock_transport: MockI2CTransport):
    sub = SubcommandEngine(mock_transport)

    # CB_ACTIVE_CELLS requires confirm_hazardous=True because hazardous=True
    with pytest.raises(SafetyLockError):
        sub.execute_write("CB_ACTIVE_CELLS", struct.pack("<H", 0x0005), confirm_hazardous=False)

    sub.execute_write("CB_ACTIVE_CELLS", struct.pack("<H", 0x0005), confirm_hazardous=True)
    assert int.from_bytes(sub.execute_read("CB_ACTIVE_CELLS"), "little") == 0x0005

    with pytest.raises(SafetyLockError):
        sub.execute_action("RESET", confirm_hazardous=False)
