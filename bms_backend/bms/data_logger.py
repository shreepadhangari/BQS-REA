"""Buffered rotating CSV & JSONL telemetry logger compatible with BQStudio & i2c.py."""

from __future__ import annotations

import csv
import datetime as dt
import json
import os
import threading
from pathlib import Path
from typing import Optional

from bms_backend.bms.monitoring_service import TelemetryFrame

CSV_HEADER: list[str] = [
    "Timestamp_UTC",
    "Elapsed_s",
    *[f"Cell{i}_mV" for i in range(1, 17)],
    "Stack_V",
    "PACK_V",
    "LD_V",
    "Current_mA",
    "Power_W",
    "IntTemp_C",
    "TS1Temp_C",
    "TS2Temp_C",
    "TS3Temp_C",
    "AlarmStatus_Hex",
    "FETStatus_Hex",
    "SafetyFaults",
    "PFFaults",
    "CBActiveMask_Hex",
    "Errors",
]


class TelemetryDataLogger:
    """Thread-safe rotating logger writing CSV and/or JSONL records per TelemetryFrame."""

    def __init__(
        self,
        *,
        csv_path: Optional[str | Path] = None,
        jsonl_path: Optional[str | Path] = None,
        max_bytes: int = 5_000_000,
        backup_count: int = 5,
    ) -> None:
        self._csv_path = Path(csv_path) if csv_path else None
        self._jsonl_path = Path(jsonl_path) if jsonl_path else None
        self._max_bytes = max_bytes
        self._backup_count = backup_count
        self._lock = threading.Lock()
        self._t0: Optional[float] = None

    def _rotate_if_needed(self, path: Path) -> None:
        if not path.exists():
            return
        if path.stat().st_size < self._max_bytes:
            return
        for idx in range(self._backup_count - 1, 0, -1):
            src = path.with_suffix(f"{path.suffix}.{idx}")
            dst = path.with_suffix(f"{path.suffix}.{idx + 1}")
            if src.exists():
                os.replace(src, dst)
        os.replace(path, path.with_suffix(f"{path.suffix}.1"))

    def log_frame(self, frame: TelemetryFrame) -> None:
        """Append one telemetry frame to enabled log sinks."""
        with self._lock:
            if self._t0 is None:
                self._t0 = frame.monotonic_s
            elapsed = round(frame.monotonic_s - self._t0, 3)

            if self._csv_path is not None:
                self._write_csv_row(self._csv_path, frame, elapsed)
            if self._jsonl_path is not None:
                self._write_jsonl_row(self._jsonl_path, frame, elapsed)

    def _write_csv_row(self, path: Path, frame: TelemetryFrame, elapsed_s: float) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._rotate_if_needed(path)
        write_header = not path.exists() or path.stat().st_size == 0

        v = frame.voltages
        c = frame.current
        p = frame.power
        t = frame.temperatures
        fet = frame.fet_status
        prot = frame.protections
        bal = frame.balancing

        iso = dt.datetime.fromtimestamp(frame.timestamp_utc, tz=dt.timezone.utc).isoformat()
        cells = [str(mv) for mv in v.cells_mv] if v is not None else [""] * 16

        row = [
            iso,
            f"{elapsed_s:.3f}",
            *cells,
            f"{v.stack_v:.3f}" if v is not None else "",
            f"{v.pack_pin_v:.3f}" if v is not None else "",
            f"{v.ld_pin_v:.3f}" if v is not None else "",
            f"{c.cc2_ma:.2f}" if c is not None else "",
            f"{p.power_w:.3f}" if p is not None else "",
            f"{t.internal_c:.2f}" if t is not None else "",
            f"{t.ts1_c:.2f}" if t is not None and t.ts1_c is not None else "",
            f"{t.ts2_c:.2f}" if t is not None and t.ts2_c is not None else "",
            f"{t.ts3_c:.2f}" if t is not None and t.ts3_c is not None else "",
            prot.alarm_status.hex_value if prot is not None else "",
            f"0x{fet.fet_status_raw:02X}" if fet is not None else "",
            "|".join(prot.active_safety_faults) if prot is not None else "",
            "|".join(prot.active_pf_faults) if prot is not None else "",
            f"0x{bal.active_cell_mask:04X}" if bal is not None else "",
            "|".join(frame.errors),
        ]

        with path.open("a", newline="", encoding="utf-8") as fh:
            if write_header:
                fh.write(f"# BQ76952 Telemetry Log (Started {iso})\n")
                csv.writer(fh).writerow(CSV_HEADER)
            csv.writer(fh).writerow(row)

    def _write_jsonl_row(self, path: Path, frame: TelemetryFrame, elapsed_s: float) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._rotate_if_needed(path)
        payload = frame.to_dict()
        payload["elapsed_s"] = elapsed_s
        with path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(payload, separators=(",", ":")) + "\n")
