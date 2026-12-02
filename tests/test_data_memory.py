"""Unit tests for Data Memory reads, writes, bounds, CONFIG_UPDATE, and verification."""

import pytest

from bms_backend.bms import DataMemoryManager
from bms_backend.device import BQ76952
from bms_backend.exceptions import ConfigUpdateError, SafetyLockError, VerificationError
from bms_backend.transport import MockI2CTransport


def test_read_only_mode_blocks_writes(ro_device: BQ76952):
    dm_mgr = DataMemoryManager(ro_device)
    cov = dm_mgr.read_parameter("Threshold", subclass="COV")
    assert cov.value == 84

    # Dry-run succeeds cleanly in READ_ONLY_MODE
    preview = dm_mgr.write_parameters({"Protections:COV:Threshold": 82}, dry_run=True)
    assert preview[0].old_value == 84
    assert preview[0].new_value == 82
    assert preview[0].applied is False

    # Actual write fails with SafetyLockError
    with pytest.raises(SafetyLockError):
        dm_mgr.write_parameters({"Protections:COV:Threshold": 82}, dry_run=False)


def test_config_update_context_manager_and_exception_cleanup(rw_device: BQ76952):
    assert rw_device.data_memory.is_in_config_update() is False

    with pytest.raises(RuntimeError):
        with rw_device.config_update():
            assert rw_device.data_memory.is_in_config_update() is True
            raise RuntimeError("Injected fault during config update")

    # try/finally guaranteed clean EXIT_CFGUPDATE!
    assert rw_device.data_memory.is_in_config_update() is False


def test_dm_write_requires_cfgupdate_bounds_and_verify(rw_device: BQ76952):
    # Direct DataMemoryEngine write outside CONFIG_UPDATE must fail loudly
    with pytest.raises(ConfigUpdateError):
        rw_device.data_memory.write_param("Protections:COV:Threshold", 80)

    # Bounds enforcement rejects invalid threshold
    with rw_device.config_update():
        with pytest.raises(ValueError):
            rw_device.data_memory.write_param("Protections:COV:Threshold", 250)

    # Atomic verified write via DataMemoryManager
    dm_mgr = DataMemoryManager(rw_device)
    changes = dm_mgr.write_parameters({"Protections:COV:Threshold": 80, "Internal Temp Offset": -2.5}, dry_run=False)
    assert len(changes) == 2
    assert dm_mgr.read_parameter("Protections:COV:Threshold").value == 80
    assert dm_mgr.read_parameter("Internal Temp Offset").value == pytest.approx(-2.5, abs=0.05)


def test_dm_read_only_parameter_and_verification_failure(
    mock_transport: MockI2CTransport, rw_device: BQ76952
):
    # Simulate hardware silently ignoring DM write -> VerificationError catches mismatch
    original_data = dict(mock_transport.data_memory)
    mock_transport.data_memory[0x9278] = 84

    class _BadWriteVerifyMock(MockI2CTransport):
        def _execute_mac_write(self, cmd: int, payload: bytes) -> None:
            if cmd == 0x9278:
                self._set_mac_response(cmd, payload)
                return  # Drop write to RAM so readback shows stale value
            super()._execute_mac_write(cmd, payload)

    bad_t = _BadWriteVerifyMock()
    bad_t.open()
    dev = BQ76952(bad_t, write_mode_enabled=True)
    with pytest.raises(VerificationError):
        with dev.config_update():
            dev.data_memory.write_param(0x9278, 79, verify=True)
    bad_t.close()
