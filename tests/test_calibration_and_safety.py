"""Tests for multi-sample calibration formulas, FET safety, balancing, and OTP gating."""

import pytest

from bms_backend.bms import (
    CAPACITY_GAIN_RATIO,
    BalancingController,
    CalibrationManager,
    FETController,
    ProtectionMonitor,
)
from bms_backend.device import BQ76952, SecurityState
from bms_backend.exceptions import SafetyLockError
from bms_backend.transport import MockI2CTransport


def test_calibration_formulas_preview_and_commit(
    mock_transport: MockI2CTransport, rw_device: BQ76952
):
    cal = CalibrationManager(rw_device, sample_count=3, sample_interval_s=0.0)

    # Preview only does not write
    preview = cal.calibrate_cells({1: 3660.0}, apply=False)
    assert preview[0].applied is False
    assert rw_device.data_memory.read_param(0x9180)[1] == 0

    # Apply with confirm=True commits & passes readback verification
    cell_res = cal.calibrate_cells({1: 3660.0, 2: 3662.0}, apply=True, confirm=True)
    assert all(r.applied for r in cell_res)
    assert rw_device.data_memory.read_param(0x9180)[1] == cell_res[0].computed_value

    div_res = cal.calibrate_divider("PACK", 5870.0, apply=True, confirm=True)
    assert div_res.applied is True
    assert rw_device.data_memory.read_param(0x91A0)[1] == div_res.computed_value

    # Board offset zero-current check
    with pytest.raises(SafetyLockError):
        cal.calibrate_board_offset(confirm_zero_current=False)

    mock_transport.state.cc2_current_ma = 0
    off_res = cal.calibrate_board_offset(confirm_zero_current=True, apply=True, confirm=True)
    assert off_res.computed_value == 0

    mock_transport.state.cc2_current_ma = -1250
    cc_res = cal.calibrate_current_gain(-1250.0, apply=True, confirm=True)
    cc_gain = cc_res[0].computed_value
    cap_gain = cc_res[1].computed_value
    assert cap_gain == pytest.approx(cc_gain * CAPACITY_GAIN_RATIO, rel=1e-4)

    temp_res = cal.calibrate_temperature_offset("ts1", 26.8, apply=True, confirm=True)
    assert temp_res.applied is True


def test_fet_idempotent_toggle_balancing_and_otp_safety(
    mock_transport: MockI2CTransport, rw_device: BQ76952
):
    fets = FETController(rw_device)
    initial = fets.read_status()
    assert initial.fet_en is True

    # Calling set_fet_enable(True) when already True does NOT blindly toggle FET_EN off
    same = fets.set_fet_enable(True, confirm=True)
    assert same.fet_en is True

    disabled = fets.set_fet_enable(False, confirm=True)
    assert disabled.fet_en is False
    assert disabled.chg_fet_on is False
    assert disabled.dsg_fet_on is False

    # Safe FET off & hazardous on gating
    assert fets.set_fet_enable(True, confirm=True).fet_en is True
    off = fets.all_fets_off()
    assert off.chg_fet_on is False and off.dsg_fet_on is False
    on = fets.all_fets_on(confirm_hazardous=True)
    assert on.chg_fet_on is True and on.dsg_fet_on is True
    assert fets.chg_pchg_off().chg_fet_on is False
    assert fets.dsg_pdsg_off().dsg_fet_on is False
    assert fets.all_fets_on(confirm_hazardous=True).fet_en is True

    # Hazardous actions rejected without confirm
    with pytest.raises(SafetyLockError):
        fets.all_fets_on(confirm_hazardous=False)
    with pytest.raises(SafetyLockError):
        fets.blow_fuse_toggle(confirm_hazardous=True, confirm_permanent_fuse=False)

    # Cell balancing control
    bal = BalancingController(rw_device)
    with pytest.raises(SafetyLockError):
        bal.set_active_cells(0x0003, confirm=False)
    b_on = bal.set_active_cells(0x0003, confirm=True)
    assert b_on.active_cells == [1, 2]
    b_off = bal.stop_balancing()
    assert b_off.active_cells == []

    # Latch recovery
    mock_transport.state.safety_status_c = 0x20  # OCDL bit
    prot = ProtectionMonitor(rw_device)
    assert "OCDL" in prot.read_status().active_safety_faults
    rec = prot.recover_latch("OCDL", confirm=True)
    assert "OCDL" not in rec.active_safety_faults

    # OTP write safety gates: requires double confirm, FULLACCESS, CONFIG_UPDATE, and OTP_WR_CHECK OK
    with pytest.raises(SafetyLockError):
        rw_device.write_otp(confirm_hazardous=True, confirm_irreversible_otp=False)

    mock_transport.faults.force_otp_blocked = True
    with pytest.raises(SafetyLockError):
        with rw_device.config_update():
            rw_device.write_otp(confirm_hazardous=True, confirm_irreversible_otp=True)

    mock_transport.faults.force_otp_blocked = False
    with rw_device.config_update():
        otp_ok = rw_device.write_otp(confirm_hazardous=True, confirm_irreversible_otp=True)
    assert otp_ok.flags["OK"] is True

    # SEAL blocks future CONFIG_UPDATE
    rw_device.seal(confirm=True)
    assert rw_device.read_state_snapshot().security_state == SecurityState.SEALED
    with pytest.raises(SafetyLockError):
        rw_device.enter_config_update()
