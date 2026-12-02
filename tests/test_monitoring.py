"""Unit tests for MonitoringService, scaling, pin ADCIN mode, derived SOC, and logger."""

import json
import time

import pytest

from bms_backend.bms import MonitoringService, TelemetryDataLogger
from bms_backend.device import BQ76952
from bms_backend.transport import MockI2CTransport
from bms_backend.utilities.config_loader import PollingConfig


def test_monitoring_scaling_adcin_and_derived_metrics(
    mock_transport: MockI2CTransport, rw_device: BQ76952, tmp_path
):
    # Configure TS2 pin (0x92FE) as ADCIN (0x03) and DA Config (0x9303) for userV=1mV, userA=10mA (0x02)
    with rw_device.config_update():
        rw_device.data_memory.write_param(0x92FE, 0x03)
        rw_device.data_memory.write_param(0x9303, 0x02)

    mock_transport.state.ts2_temp_0p1k = 1234  # Should report as 1234 mV ADCIN, NOT Celsius!
    mock_transport.state.cc2_current_ma = -250  # With 10 mA/LSB -> -2500.0 mA

    cfg = PollingConfig(enable_soc_estimator=True, nominal_capacity_mah=5000.0)
    mon = MonitoringService(rw_device, config=cfg)
    frame = mon.poll_once(force_medium=True, force_slow=True)

    assert frame.errors == []
    assert frame.voltages is not None
    assert len(frame.voltages.cells_mv) == 16
    assert frame.voltages.user_volts_mv_per_lsb == 1.0
    assert frame.current is not None
    assert frame.current.cc2_ma == -2500.0
    assert frame.power is not None
    assert frame.power.source == "APPLICATION_DERIVED"
    assert frame.power.hardware_supported is False
    assert frame.soc_estimate is not None
    assert frame.soc_estimate.source == "APPLICATION_DERIVED"
    assert frame.temperatures is not None
    assert frame.temperatures.channels["ts2"].mode == "ADCIN"
    assert frame.temperatures.channels["ts2"].adcin_mv == 1234
    assert frame.temperatures.ts2_c is None

    # CSV + JSONL logging + file rotation
    csv_path = tmp_path / "telemetry.csv"
    jsonl_path = tmp_path / "telemetry.jsonl"
    tlog = TelemetryDataLogger(csv_path=csv_path, jsonl_path=jsonl_path, max_bytes=300, backup_count=2)
    for _ in range(5):
        tlog.log_frame(mon.poll_once(force_medium=True))

    assert csv_path.exists()
    assert jsonl_path.exists()
    assert (tmp_path / "telemetry.jsonl.1").exists()
    first_json = json.loads(jsonl_path.read_text(encoding="utf-8").splitlines()[0])
    assert "voltages" in first_json


def test_monitoring_does_not_fabricate_zeros_on_bus_error(
    mock_transport: MockI2CTransport, ro_device: BQ76952
):
    mon = MonitoringService(ro_device)
    mon.poll_once(force_medium=True, force_slow=True)  # Prime cached config/units

    mock_transport.faults.nack_next_reads = 6  # Fail voltage, current, FET, protection reads
    frame = mon.poll_once(force_medium=False, force_slow=False)

    assert frame.voltages is None
    assert frame.current is None
    assert frame.power is None
    assert frame.stale is True
    assert len(frame.errors) >= 4
