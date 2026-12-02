"""Demonstrates .gg.csv export, diff preview (dry-run), backup, and verified apply."""

from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bms_backend.bms import ConfigurationManager
from bms_backend.device import BQ76952
from bms_backend.transport import I2CTransport, MockI2CTransport


def main() -> int:
    parser = argparse.ArgumentParser(description="BQ76952 .gg.csv configuration workflow.")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--apply", action="store_true", help="Commit edited threshold to device")
    args = parser.parse_args()

    transport = MockI2CTransport() if args.mock else I2CTransport(bus=1, address=0x08)
    device = BQ76952(transport, write_mode_enabled=args.apply)
    device.connect()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp_path = Path(tmpdir)
            mgr = ConfigurationManager(device, backup_dir=tmp_path / "backups")

            exported = mgr.export_gg_csv(tmp_path / "exported.gg.csv")
            print(f"Exported full RAM Data Memory to {exported}")

            sample_gg = tmp_path / "change_cov.gg.csv"
            sample_gg.write_text(
                "* Minimal sample change\n"
                "Class,Subclass,Name,Value,Unit\n"
                "Protections,COV,Threshold,82,50.6mV step\n",
                encoding="utf-8",
            )
            preview = mgr.import_gg_csv(sample_gg, dry_run=True)
            print(f"Dry-run diff count: {preview['changed_count']}")
            for diff in preview["diffs"]:
                print(f"  {diff.name}: {diff.current_value} -> {diff.target_value}")

            if args.apply:
                res = mgr.import_gg_csv(sample_gg, dry_run=False, verify=True)
                print(f"Applied {res['applied_count']} parameter(s); backup={res['backup_path']}")
    finally:
        device.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
