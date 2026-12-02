"""BQ76952 MAC subcommand and Data Memory checksum calculations (0x3E..0x61)."""

from __future__ import annotations

from bms_backend.exceptions import MACChecksumError, MACProtocolError

MAC_CMD_LO_REG = 0x3E
MAC_CMD_HI_REG = 0x3F
MAC_BUFFER_START_REG = 0x40
MAC_BUFFER_END_REG = 0x5F
MAC_BUFFER_MAX_BYTES = 32
MAC_CHECKSUM_REG = 0x60
MAC_LENGTH_REG = 0x61
MAC_FULL_BLOCK_SIZE = 36  # 0x3E..0x61 inclusive


def compute_mac_checksum(cmd_lo: int, cmd_hi: int, payload: bytes) -> int:
    """Compute BQ76952 MAC checksum: (~((cmd_lo + cmd_hi + sum(payload)) & 0xFF)) & 0xFF."""
    total = (cmd_lo & 0xFF) + (cmd_hi & 0xFF) + sum(payload)
    return (~(total & 0xFF)) & 0xFF


def compute_mac_length(payload_len: int) -> int:
    """Compute MAC length byte (0x61): 4 + payload_len (cmd_lo, cmd_hi, chksum, len)."""
    if not (0 <= payload_len <= MAC_BUFFER_MAX_BYTES):
        raise MACProtocolError(f"MAC payload length out of bounds (0..32): {payload_len}")
    return 4 + payload_len


def parse_and_verify_mac_frame(expected_cmd: int, frame: bytes) -> bytes:
    """Verify full 36-byte MAC block (0x3E..0x61) and return verified payload bytes."""
    if len(frame) != MAC_FULL_BLOCK_SIZE:
        raise MACProtocolError(
            f"Expected {MAC_FULL_BLOCK_SIZE}-byte MAC frame (0x3E..0x61), got {len(frame)}",
            register=MAC_CMD_LO_REG,
        )

    rx_lo = frame[0]
    rx_hi = frame[1]
    rx_cmd = rx_lo | (rx_hi << 8)
    if rx_cmd != (expected_cmd & 0xFFFF):
        raise MACProtocolError(
            f"MAC command echo mismatch: expected 0x{expected_cmd:04X}, got 0x{rx_cmd:04X}",
            register=MAC_CMD_LO_REG,
        )

    total_len = frame[35]  # register 0x61
    if not (4 <= total_len <= MAC_FULL_BLOCK_SIZE):
        raise MACProtocolError(
            f"Invalid MAC data length at 0x61: {total_len} (expected 4..{MAC_FULL_BLOCK_SIZE})",
            register=MAC_LENGTH_REG,
        )

    payload_len = total_len - 4
    payload = frame[2 : 2 + payload_len]
    rx_checksum = frame[34]  # register 0x60
    exp_checksum = compute_mac_checksum(rx_lo, rx_hi, payload)
    if rx_checksum != exp_checksum:
        raise MACChecksumError(
            f"MAC checksum mismatch for 0x{expected_cmd:04X}: "
            f"expected 0x{exp_checksum:02X}, got 0x{rx_checksum:02X}",
            register=MAC_CHECKSUM_REG,
            expected_checksum=exp_checksum,
            received_checksum=rx_checksum,
        )

    return bytes(payload)
