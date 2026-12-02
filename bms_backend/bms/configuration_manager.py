"""BQStudio-compatible .gg.csv Data Memory exporter, parser, diff, and safe applier."""

from __future__ import annotations

import csv
import datetime as dt
import io
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional

from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import SafetyLockError
from bms_backend.utilities.logging_setup import AUDIT_LOGGER_NAME
from bms_backend.utilities.spec_loader import DataMemoryParamSpec

audit_logger = logging.getLogger(AUDIT_LOGGER_NAME)


@dataclass(frozen=True)
class GGCSVEntry:
    param_class: str
    subclass: str
    name: str
    value_raw: str
    parsed_value: int | float
    unit: str
    spec: DataMemoryParamSpec


@dataclass(frozen=True)
class GGCSVDiffItem:
    address_hex: str
    param_class: str
    subclass: str
    name: str
    current_value: int | float | bytes
    target_value: int | float
    unit: str
    changed: bool


class ConfigurationManager:
    """Handles BQStudio-compatible .gg.csv import/export, diffing, backup, and verified apply."""

    def __init__(self, device: BQ76952, *, backup_dir: str | Path = "backups") -> None:
        self._device = device
        self._backup_dir = Path(backup_dir)

    @staticmethod
    def _parse_csv_number(raw_str: str, spec: DataMemoryParamSpec) -> int | float:
        s = raw_str.strip()
        if s.lower().startswith("0x") or spec.data_type in {"H1", "H2"}:
            if s.lower().startswith("0x"):
                return int(s, 16)
            return int(s)
        if spec.data_type == "F4" or "." in s or "e" in s.lower():
            return float(s)
        return int(s)

    @staticmethod
    def _format_csv_value(value: int | float | bytes, spec: DataMemoryParamSpec) -> str:
        if isinstance(value, bytes):
            return f"0x{value.hex().upper()}"
        if spec.data_type == "H1":
            return f"0x{int(value) & 0xFF:02X}"
        if spec.data_type == "H2":
            return f"0x{int(value) & 0xFFFF:04X}"
        if spec.data_type == "F4":
            return f"{float(value):.6g}"
        if isinstance(value, float):
            if spec.scale != 1.0:
                return f"{value:.2f}"
            return str(int(round(value)))
        return str(value)

    def parse_gg_csv_text(self, csv_text: str) -> list[GGCSVEntry]:
        """Parse BQStudio .gg.csv content, skipping '*' comments and validating against DM spec."""
        lines = [
            line
            for line in csv_text.splitlines()
            if line.strip() and not line.lstrip().startswith("*")
        ]
        if not lines:
            return []

        reader = csv.DictReader(io.StringIO("\n".join(lines)))
        entries: list[GGCSVEntry] = []
        for row in reader:
            cls = (row.get("Class") or "").strip()
            sub = (row.get("Subclass") or "").strip()
            name = (row.get("Name") or "").strip()
            val_s = (row.get("Value") or "").strip()
            unit = (row.get("Unit") or "").strip()
            if not name:
                continue

            param = self._device.spec.get_dm_param(
                name,
                param_class=cls or None,
                subclass=sub or None,
            )
            parsed = self._parse_csv_number(val_s, param)
            entries.append(
                GGCSVEntry(
                    param_class=param.param_class,
                    subclass=param.subclass,
                    name=param.name,
                    value_raw=val_s,
                    parsed_value=parsed,
                    unit=unit or param.unit,
                    spec=param,
                )
            )
        return entries

    def parse_gg_csv_file(self, path: str | Path) -> list[GGCSVEntry]:
        text = Path(path).read_text(encoding="utf-8")
        return self.parse_gg_csv_text(text)

    def render_gg_csv_text(self, *, device_info_comment: bool = True) -> str:
        """Read all Data Memory parameters from device RAM and serialize to .gg.csv text."""
        buf = io.StringIO()
        now_str = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        buf.write("* Texas Instruments Data Flash File (BQ76952 Python Backend Export)\n")
        if device_info_comment:
            try:
                info = self._device.read_device_info()
                buf.write(f"* Device Number: {info.device_number_hex}\n")
                buf.write(f"* Firmware Version: {info.fw_version}\n")
                buf.write(f"* Build Number: {info.build_bcd}\n")
            except Exception:
                buf.write("* Device Info: Unavailable\n")
        buf.write(f"* Timestamp: {now_str}\n")

        writer = csv.writer(buf, lineterminator="\n")
        writer.writerow(["Class", "Subclass", "Name", "Value", "Unit"])
        for param in self._device.spec.data_memory_params:
            _, val = self._device.data_memory.read_param(param.address)
            writer.writerow(
                [
                    param.param_class,
                    param.subclass,
                    param.name,
                    self._format_csv_value(val, param),
                    param.unit,
                ]
            )
        return buf.getvalue()

    def export_gg_csv(self, output_path: str | Path) -> Path:
        """Export full device Data Memory to a BQStudio-compatible .gg.csv file."""
        target = Path(output_path)
        target.parent.mkdir(parents=True, exist_ok=True)
        content = self.render_gg_csv_text()
        target.write_text(content, encoding="utf-8")
        audit_logger.info("Exported Data Memory .gg.csv to %s", target)
        return target

    def diff_gg_csv(self, entries: list[GGCSVEntry]) -> list[GGCSVDiffItem]:
        """Compare parsed .gg.csv entries against current device Data Memory values."""
        diffs: list[GGCSVDiffItem] = []
        for entry in entries:
            _, cur = self._device.data_memory.read_param(entry.spec.address)
            if isinstance(cur, float) or isinstance(entry.parsed_value, float):
                changed = abs(float(cur) - float(entry.parsed_value)) > 1e-4
            else:
                changed = int(cur) != int(entry.parsed_value)
            diffs.append(
                GGCSVDiffItem(
                    address_hex=f"0x{entry.spec.address:04X}",
                    param_class=entry.param_class,
                    subclass=entry.subclass,
                    name=entry.name,
                    current_value=cur,
                    target_value=entry.parsed_value,
                    unit=entry.unit,
                    changed=changed,
                )
            )
        return diffs

    def create_backup(self, *, label: str = "pre_write") -> Path:
        """Save pre-write .gg.csv backup snapshot before modifying Data Memory."""
        self._backup_dir.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d_%H%M%S")
        backup_path = self._backup_dir / f"bq76952_backup_{label}_{stamp}.gg.csv"
        return self.export_gg_csv(backup_path)

    def import_gg_csv(
        self,
        source: str | Path,
        *,
        dry_run: bool = False,
        only_changed: bool = True,
        create_backup: bool = True,
        verify: bool = True,
        allow_readonly_skip: bool = True,
    ) -> dict[str, Any]:
        """Parse, diff, backup, atomically apply, and verify a .gg.csv configuration file."""
        entries = self.parse_gg_csv_file(source)
        diffs = self.diff_gg_csv(entries)
        to_apply = [
            (e, d)
            for e, d in zip(entries, diffs)
            if (d.changed or not only_changed)
        ]

        if dry_run:
            return {
                "dry_run": True,
                "total_entries": len(entries),
                "changed_count": sum(1 for d in diffs if d.changed),
                "applied_count": 0,
                "backup_path": None,
                "diffs": [d for d in diffs if d.changed],
            }

        self._device.require_write_mode("IMPORT_GG_CSV")
        backup_path: Optional[Path] = None
        if create_backup and to_apply:
            backup_path = self.create_backup(label="gg_import")

        applied: list[GGCSVDiffItem] = []
        skipped_readonly: list[str] = []

        if to_apply:
            with self._device.config_update():
                for entry, diff_item in to_apply:
                    if not entry.spec.writable:
                        if allow_readonly_skip:
                            skipped_readonly.append(entry.name)
                            continue
                        raise SafetyLockError(
                            f"Parameter '{entry.name}' in .gg.csv is marked read-only"
                        )
                    self._device.data_memory.write_param(
                        entry.spec.address,
                        entry.parsed_value,
                        verify=verify,
                    )
                    applied.append(diff_item)
            self._device.invalidate_cached_units()

        audit_logger.info(
            "Imported .gg.csv '%s': applied=%d skipped_readonly=%d backup=%s",
            source,
            len(applied),
            len(skipped_readonly),
            backup_path,
        )
        return {
            "dry_run": False,
            "total_entries": len(entries),
            "changed_count": sum(1 for d in diffs if d.changed),
            "applied_count": len(applied),
            "skipped_readonly": skipped_readonly,
            "backup_path": str(backup_path) if backup_path else None,
            "diffs": applied,
        }
