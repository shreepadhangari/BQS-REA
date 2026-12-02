"""Unit tests for direct I2C command engine and status bitfield decoders."""

import pytest

from bms_backend.exceptions import SafetyLockError
from bms_backend.protocol import CommandEngine, RegisterEngine, SubcommandEngine
from bms_backend.transport import MockI2CTransport


def test_direct_register_reads_and_block_transfer(mock_transport: MockI2CTransport):
    cmd = CommandEngine(mock_transport)
    assert cmd.read_raw_value(0x14) == 3650
    assert cmd.read_raw_value("Cell 16 Voltage") == 3680
    assert cmd.read_raw_value(0x3A) == -1250
    block = cmd.read_block(0x14, 38)
    assert len(block) == 38


def test_direct_read_only_guards_and_alarm_clear(mock_transport: MockI2CTransport):
    cmd = CommandEngine(mock_transport)
    with pytest.raises(SafetyLockError):
        cmd.write_raw(0x14, 3700)

    # 0x00 Control Status quirk protected unless explicitly allowed
    with pytest.raises(SafetyLockError):
        cmd.write_raw(0x00, 0x0001)

    mock_transport.state.alarm_status = 0x0085
    cmd.clear_alarm_flags(0x0005)
    assert cmd.read_raw_value(0x62) == 0x0080


def test_bitfield_decoding_battery_safety_pf_fet(mock_transport: MockI2CTransport):
    mock_transport.state.safety_status_a = 0x08  # COV bit 3
    mock_transport.state.pf_status_b = 0x02      # DFETF bit 1
    mock_transport.state.fet_status = 0x05       # CHG_FET + DSG_FET

    cmd = CommandEngine(mock_transport)
    sub = SubcommandEngine(mock_transport)
    reg = RegisterEngine(cmd, sub)

    batt = reg.read_decoded_direct(0x12)
    assert batt.flags["SEC1:SEC0"] == "FULLACCESS"
    assert batt.flags["OTPB"] is True

    ss_a = reg.read_decoded_direct(0x03)
    assert "COV" in ss_a.active_flags

    pf_b = reg.read_decoded_direct(0x0D)
    assert "DFETF" in pf_b.active_flags

    fet = reg.read_decoded_direct(0x7F)
    assert set(fet.active_flags) == {"CHG_FET", "DSG_FET"}

    mfg = reg.read_manufacturing_status()
    assert mfg.flags["FET_EN"] is True
