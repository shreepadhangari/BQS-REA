"""Unit tests for BQ76952 numeric/bitfield/float32 codecs and spec loader."""

import math
import pytest

from bms_backend.protocol.codecs import (
    decode_physical_value,
    decode_raw_value,
    encode_physical_value,
    encode_raw_value,
    validate_dm_bounds,
)
from bms_backend.utilities.spec_loader import load_device_spec


def test_integer_and_endianness_codecs():
    assert decode_raw_value(b"\x95\x76", "U2", "little") == 0x7695
    assert decode_raw_value(b"\x76\x95", "U2", "big") == 0x7695
    assert decode_raw_value(b"\x1e\xfb", "I2", "little") == -1250
    assert decode_raw_value(b"\xf6", "I1", "little") == -10
    assert encode_raw_value(-10, "I1", 1, "little") == b"\xf6"
    assert encode_raw_value(-1250, "I2", 2, "little") == b"\x1e\xfb"


def test_ieee754_f4_roundtrip_and_nan_guard():
    raw = encode_raw_value(7.4768, "F4", 4, "little")
    assert len(raw) == 4
    decoded = decode_raw_value(raw, "F4", "little")
    assert math.isclose(decoded, 7.4768, rel_tol=1e-6)

    with pytest.raises(ValueError):
        encode_raw_value(float("nan"), "F4", 4, "little")

    with pytest.raises(ValueError):
        decode_raw_value(b"\x00\x00\xc0\x7f", "F4", "little")


def test_physical_scale_roundtrip_and_bounds():
    spec = load_device_spec()
    temp_off = spec.get_dm_param("Internal Temp Offset")
    raw = encode_physical_value(-2.5, temp_off.data_type, temp_off.width_bytes, scale=temp_off.scale)
    assert raw == b"\xe7"  # -25 signed i8
    val = decode_physical_value(raw, temp_off.data_type, scale=temp_off.scale)
    assert math.isclose(val, -2.5, abs_tol=1e-5)

    validate_dm_bounds(-12.8, temp_off)
    with pytest.raises(ValueError):
        validate_dm_bounds(15.0, temp_off)

    # Hierarchical naming helper Class:Subclass:Name
    cov_th = spec.get_dm_param("Protections:COV:Threshold")
    assert cov_th.address == 0x9278
