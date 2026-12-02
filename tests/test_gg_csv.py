"""Tests for BQStudio-compatible .gg.csv export, diff, backup, and verified import."""

from pathlib import Path

import pytest

from bms_backend.bms import ConfigurationManager, DataMemoryManager
from bms_backend.device import BQ76952
from bms_backend.exceptions import SafetyLockError


def test_gg_csv_export_import_backup_and_diff(
    ro_device: BQ76952, rw_device: BQ76952, sample_gg_csv_path: Path, tmp_path: Path
):
    ro_mgr = ConfigurationManager(ro_device, backup_dir=tmp_path / "backups")

    # Export works safely in read-only mode
    exported_path = ro_mgr.export_gg_csv(tmp_path / "full_export.gg.csv")
    text = exported_path.read_text(encoding="utf-8")
    assert "* Texas Instruments Data Flash File" in text
    assert "Protections,COV,Threshold,84," in text

    # Dry-run diff succeeds cleanly without writing
    dry = ro_mgr.import_gg_csv(sample_gg_csv_path, dry_run=True)
    assert dry["dry_run"] is True
    changed_names = {d.name for d in dry["diffs"]}
    assert {"Vcell Offset", "Internal Temp Offset", "Threshold", "Delay"}.issubset(changed_names)

    # Actual import blocked in read-only mode
    with pytest.raises(SafetyLockError):
        ro_mgr.import_gg_csv(sample_gg_csv_path, dry_run=False)

    # Writable device applies, creates pre-write backup, and passes readback verification
    rw_mgr = ConfigurationManager(rw_device, backup_dir=tmp_path / "backups")
    result = rw_mgr.import_gg_csv(sample_gg_csv_path, dry_run=False, verify=True)
    assert result["dry_run"] is False
    assert result["applied_count"] >= 4
    assert result["backup_path"] is not None
    assert Path(result["backup_path"]).exists()

    dm = DataMemoryManager(rw_device)
    assert dm.read_parameter("Vcell Offset").value == 5
    assert dm.read_parameter("Internal Temp Offset").value == pytest.approx(1.5, abs=0.05)
    assert dm.read_parameter("Protections:CUV:Threshold").value == 51
    assert dm.read_parameter("Protections:COV:Threshold").value == 82
    assert dm.read_parameter("Protections:OCC:Delay").value == 6
