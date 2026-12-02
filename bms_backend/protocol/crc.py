"""Wire-level CRC-8 (SMBus polynomial 0x07, init 0x00) for BQ76952 I2C framing.

Implements the exact framing rules reverse-engineered from TI CMAPI.dll
(SDKI2CCRCWriteBlock / SDKI2CCRCReadBlock) and bq80xrw.dll.
"""

from __future__ import annotations

from bms_backend.exceptions import I2CCRCError

CRC8_POLY = 0x07
CRC8_INIT = 0x00


def _build_crc8_table() -> tuple[int, ...]:
    table: list[int] = []
    for byte in range(256):
        crc = byte
        for _ in range(8):
            if crc & 0x80:
                crc = ((crc << 1) ^ CRC8_POLY) & 0xFF
            else:
                crc = (crc << 1) & 0xFF
        table.append(crc)
    return tuple(table)


CRC8_TABLE: tuple[int, ...] = _build_crc8_table()


def crc8_update(crc: int, data: bytes | bytearray | list[int]) -> int:
    """Update a running CRC-8/SMBus state over a sequence of bytes."""
    state = crc & 0xFF
    for b in data:
        state = CRC8_TABLE[state ^ (b & 0xFF)]
    return state


def crc8_compute(data: bytes | bytearray | list[int], init: int = CRC8_INIT) -> int:
    """Compute CRC-8 (poly 0x07, init 0x00) over a byte sequence."""
    return crc8_update(init, data)


def build_crc_write_payload(addr_7bit: int, reg: int, data: bytes) -> bytes:
    """Interleave each payload byte with its BQ76952 wire CRC-8 byte.

    Packet transmitted after register address:
      [reg, d0, crc0, d1, crc1, ...]
    where:
      crc0 = CRC8([addr_w, reg, d0])
      crc_i = CRC8([d_i]) for i >= 1
    Returns the full byte sequence starting with ``reg``.
    """
    if not data:
        return bytes([reg & 0xFF])

    addr_w = (addr_7bit << 1) & 0xFE
    out = bytearray([reg & 0xFF])

    crc0 = crc8_compute([addr_w, reg & 0xFF, data[0]])
    out.append(data[0])
    out.append(crc0)

    for b in data[1:]:
        out.append(b)
        out.append(CRC8_TABLE[b])

    return bytes(out)


def verify_and_strip_crc_read_payload(
    addr_7bit: int,
    reg: int,
    wire_bytes: bytes,
    expected_data_len: int,
) -> bytes:
    """Verify wire-level CRC-8 bytes from a Repeated-Start read and return data bytes.

    Expected ``wire_bytes`` length is ``2 * expected_data_len``:
      [d0, crc0, d1, crc1, ...]
    where:
      crc0_expected = CRC8([addr_w, reg, addr_r, d0])
      crc_i_expected = CRC8([d_i]) for i >= 1
    """
    expected_wire_len = expected_data_len * 2
    if len(wire_bytes) != expected_wire_len:
        raise I2CCRCError(
            f"Expected {expected_wire_len} CRC-interleaved wire bytes, got {len(wire_bytes)}",
            address=addr_7bit,
            register=reg,
        )

    if expected_data_len == 0:
        return b""

    addr_w = (addr_7bit << 1) & 0xFE
    addr_r = addr_w | 0x01
    out = bytearray(expected_data_len)

    d0 = wire_bytes[0]
    rx_crc0 = wire_bytes[1]
    exp_crc0 = crc8_compute([addr_w, reg & 0xFF, addr_r, d0])
    if rx_crc0 != exp_crc0:
        raise I2CCRCError(
            f"I2C read CRC mismatch at byte 0 for reg 0x{reg:02X}: "
            f"expected 0x{exp_crc0:02X}, got 0x{rx_crc0:02X}",
            address=addr_7bit,
            register=reg,
            expected_crc=exp_crc0,
            received_crc=rx_crc0,
            byte_index=0,
        )
    out[0] = d0

    for idx in range(1, expected_data_len):
        di = wire_bytes[2 * idx]
        rx_crc = wire_bytes[2 * idx + 1]
        exp_crc = CRC8_TABLE[di]
        if rx_crc != exp_crc:
            raise I2CCRCError(
                f"I2C read CRC mismatch at byte {idx} for reg 0x{reg:02X}: "
                f"expected 0x{exp_crc:02X}, got 0x{rx_crc:02X}",
                address=addr_7bit,
                register=reg,
                expected_crc=exp_crc,
                received_crc=rx_crc,
                byte_index=idx,
            )
        out[idx] = di

    return bytes(out)
