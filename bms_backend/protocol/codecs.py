"""Binary codecs and bitfield decoders for BQ76952 registers and Data Memory."""

from __future__ import annotations

import math
import struct
from typing import Any

from bms_backend.utilities.spec_loader import DataMemoryParamSpec

# Maps BQ76952 type code -> (struct format char, byte width, is_float)
_CODEC_TABLE: dict[str, tuple[str, int, bool]] = {
    "U1": ("B", 1, False),
    "H1": ("B", 1, False),
    "I1": ("b", 1, False),
    "U2": ("H", 2, False),
    "H2": ("H", 2, False),
    "I2": ("h", 2, False),
    "U4": ("I", 4, False),
    "I4": ("i", 4, False),
    "F4": ("f", 4, True),
}


def decode_raw_value(
    raw: bytes,
    data_type: str,
    endianness: str = "little",
) -> int | float | bytes:
    """Decode raw bytes according to BQ76952 data type and endianness."""
    dtype = data_type.upper()
    if dtype == "BYTES":
        return bytes(raw)
    if dtype not in _CODEC_TABLE:
        raise ValueError(f"Unsupported BQ76952 data type: {data_type}")

    fmt_char, expected_width, _ = _CODEC_TABLE[dtype]
    if len(raw) != expected_width:
        raise ValueError(
            f"Width mismatch decoding {dtype}: expected {expected_width} bytes, got {len(raw)}"
        )

    prefix = ">" if endianness.lower() == "big" else "<"
    val = struct.unpack(f"{prefix}{fmt_char}", raw)[0]
    if isinstance(val, float) and not math.isfinite(val):
        raise ValueError(f"Non-finite IEEE-754 float32 decoded from {raw.hex()}")
    return val


def encode_raw_value(
    value: int | float | bytes,
    data_type: str,
    width_bytes: int,
    endianness: str = "little",
) -> bytes:
    """Encode an integer, float, or bytes value into raw BQ76952 wire bytes."""
    dtype = data_type.upper()
    if dtype == "BYTES":
        if not isinstance(value, (bytes, bytearray)):
            raise TypeError(f"BYTES codec requires bytes payload, got {type(value).__name__}")
        raw = bytes(value)
        if len(raw) != width_bytes:
            raise ValueError(f"Expected {width_bytes} bytes, got {len(raw)}")
        return raw

    if dtype not in _CODEC_TABLE:
        raise ValueError(f"Unsupported BQ76952 data type: {data_type}")

    fmt_char, expected_width, is_float = _CODEC_TABLE[dtype]
    if width_bytes != expected_width:
        raise ValueError(
            f"Configured width {width_bytes} disagrees with {dtype} width {expected_width}"
        )

    prefix = ">" if endianness.lower() == "big" else "<"
    if is_float:
        fval = float(value)
        if not math.isfinite(fval):
            raise ValueError(f"Cannot encode non-finite float: {value}")
        return struct.pack(f"{prefix}{fmt_char}", fval)

    ival = int(round(float(value))) if isinstance(value, float) else int(value)
    return struct.pack(f"{prefix}{fmt_char}", ival)


def decode_physical_value(
    raw: bytes,
    data_type: str,
    *,
    endianness: str = "little",
    scale: float = 1.0,
    offset: float = 0.0,
) -> int | float | bytes:
    """Decode raw bytes and apply linear engineering scale/offset."""
    decoded = decode_raw_value(raw, data_type, endianness=endianness)
    if isinstance(decoded, bytes):
        return decoded
    if data_type.upper() in {"H1", "H2"} and scale == 1.0 and offset == 0.0:
        return int(decoded)
    if scale == 1.0 and offset == 0.0:
        return decoded
    return float(decoded) * scale + offset


def encode_physical_value(
    physical: int | float | bytes,
    data_type: str,
    width_bytes: int,
    *,
    endianness: str = "little",
    scale: float = 1.0,
    offset: float = 0.0,
) -> bytes:
    """Convert engineering units back into raw bytes according to spec."""
    if isinstance(physical, (bytes, bytearray)):
        return encode_raw_value(bytes(physical), data_type, width_bytes, endianness)
    if scale == 0.0:
        raise ValueError("Codec scale factor cannot be zero")
    raw_val: int | float
    if data_type.upper() == "F4":
        raw_val = (float(physical) - offset) / scale
    elif scale == 1.0 and offset == 0.0:
        raw_val = int(round(float(physical))) if isinstance(physical, float) else int(physical)
    else:
        raw_val = int(round((float(physical) - offset) / scale))
    return encode_raw_value(raw_val, data_type, width_bytes, endianness)


def validate_dm_bounds(value: int | float, param: DataMemoryParamSpec) -> None:
    """Verify physical/raw parameter value against Data Memory specification limits."""
    numeric = float(value)
    if not math.isfinite(numeric):
        raise ValueError(f"Non-finite value for {param.name}: {value}")
    if numeric < float(param.min_value) or numeric > float(param.max_value):
        raise ValueError(
            f"Value {value} for '{param.name}' (0x{param.address:04X}) out of range "
            f"[{param.min_value}, {param.max_value}] {param.unit}".strip()
        )
