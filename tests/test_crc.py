"""Unit tests for TI BQ76952 wire-level CRC-8 (poly 0x07, init 0x00) framing."""

import pytest

from bms_backend.exceptions import I2CCRCError
from bms_backend.protocol.crc import (
    CRC8_TABLE,
    build_crc_write_payload,
    crc8_compute,
    verify_and_strip_crc_read_payload,
)


def _reference_crc8(data: list[int]) -> int:
    crc = 0x00
    for byte in data:
        crc ^= byte & 0xFF
        for _ in range(8):
            crc = ((crc << 1) ^ 0x07) & 0xFF if (crc & 0x80) else (crc << 1) & 0xFF
    return crc


def test_crc8_table_matches_bitwise_reference():
    for val in range(256):
        assert CRC8_TABLE[val] == _reference_crc8([val])

    vectors = [
        [0x10, 0x3E, 0x01],
        [0x10, 0x14, 0x11, 0x42],
        [0xAA, 0xBB, 0xCC, 0xDD],
    ]
    for vec in vectors:
        assert crc8_compute(vec) == _reference_crc8(vec)


def test_build_crc_write_payload_first_vs_subsequent_bytes():
    # addr 0x08 -> addr_w = 0x10, reg = 0x3E, payload = [0x01, 0x00]
    wire = build_crc_write_payload(0x08, 0x3E, bytes([0x01, 0x00]))
    exp_crc0 = _reference_crc8([0x10, 0x3E, 0x01])
    exp_crc1 = _reference_crc8([0x00])
    assert wire == bytes([0x3E, 0x01, exp_crc0, 0x00, exp_crc1])


def test_verify_and_strip_crc_read_payload_valid():
    # addr_w=0x10, reg=0x14, addr_r=0x11, data=[0x42, 0x0E]
    c0 = _reference_crc8([0x10, 0x14, 0x11, 0x42])
    c1 = _reference_crc8([0x0E])
    stripped = verify_and_strip_crc_read_payload(0x08, 0x14, bytes([0x42, c0, 0x0E, c1]), 2)
    assert stripped == bytes([0x42, 0x0E])


def test_verify_crc_detects_first_and_subsequent_byte_corruption():
    c0 = _reference_crc8([0x10, 0x14, 0x11, 0x42])
    c1 = _reference_crc8([0x0E])

    with pytest.raises(I2CCRCError) as exc0:
        verify_and_strip_crc_read_payload(0x08, 0x14, bytes([0x42, c0 ^ 0xFF, 0x0E, c1]), 2)
    assert exc0.value.byte_index == 0

    with pytest.raises(I2CCRCError) as exc1:
        verify_and_strip_crc_read_payload(0x08, 0x14, bytes([0x42, c0, 0x0E, c1 ^ 0x01]), 2)
    assert exc1.value.byte_index == 1

    with pytest.raises(I2CCRCError):
        verify_and_strip_crc_read_payload(0x08, 0x14, bytes([0x42, c0]), 2)
