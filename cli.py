"""Production CLI entrypoint for TI BQ76952 monitor, configuration, calibration, and API."""

from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from bms_backend.bms import (
    BalancingController,
    CalibrationManager,
    ConfigurationManager,
    DataMemoryManager,
    DiagnosticManager,
    FETController,
    MonitoringService,
    ProtectionMonitor,
    TelemetryDataLogger,
)
from bms_backend.device import BQ76952
from bms_backend.transport import BaseI2CTransport, I2CTransport, MockI2CTransport, RetryPolicy
from bms_backend.utilities import AppConfig, load_config, setup_logging


def _parse_int(value: str) -> int:
    return int(value, 0)


def _parse_number(value: str) -> int | float:
    s = value.strip()
    if s.lower().startswith("0x"):
        return int(s, 16)
    if "." in s or "e" in s.lower():
        return float(s)
    return int(s)


def _create_transport(args: argparse.Namespace, cfg: AppConfig) -> BaseI2CTransport:
    use_mock = bool(args.mock or cfg.i2c.use_mock)
    bus = args.bus if args.bus is not None else cfg.i2c.bus
    addr = args.addr if args.addr is not None else cfg.i2c.address
    crc = bool(args.crc or cfg.i2c.crc_enabled)

    if use_mock:
        return MockI2CTransport(address=addr, crc_enabled=crc)
    return I2CTransport(
        bus=bus,
        address=addr,
        crc_enabled=crc,
        retry_policy=RetryPolicy(
            max_read_retries=cfg.i2c.max_read_retries,
            base_delay_s=cfg.i2c.retry_base_delay_s,
        ),
    )


def _add_common_flags(target: argparse.ArgumentParser, *, suppress_defaults: bool) -> None:
    kw = {"default": argparse.SUPPRESS} if suppress_defaults else {}
    target.add_argument("--config", type=str, help="Path to YAML config file", **({"default": None} if not suppress_defaults else kw))
    target.add_argument("--bus", type=int, help="Linux I2C bus number (default from config: 1)", **({"default": None} if not suppress_defaults else kw))
    target.add_argument("--addr", type=_parse_int, help="7-bit I2C address (default: 0x08)", **({"default": None} if not suppress_defaults else kw))
    target.add_argument("--crc", action="store_true", help="Enable wire-level CRC-8 (0x07 poly)", **kw)
    target.add_argument("--mock", action="store_true", help="Use explicit MockI2CTransport simulator (no silent fallback)", **kw)
    target.add_argument("--allow-writes", action="store_true", help="Explicitly unlock write operations (otherwise READ_ONLY_MODE)", **kw)
    target.add_argument("--json", action="store_true", help="Print machine-readable JSON output", **kw)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="bq76952-cli",
        description="TI BQStudio-equivalent Python backend CLI for BQ76952 EVM over Raspberry Pi I2C.",
    )
    _add_common_flags(parser, suppress_defaults=False)

    sub_common = argparse.ArgumentParser(add_help=False)
    _add_common_flags(sub_common, suppress_defaults=True)

    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("info", parents=[sub_common], help="Read DEVICE_NUMBER, FW_VERSION, HW_VERSION, and DeviceState")

    mon = sub.add_parser("monitor", parents=[sub_common], help="Acquire live voltage, current, power, temp, and fault telemetry")
    mon.add_argument("--samples", type=int, default=1, help="Number of snapshots to poll (0 = continuous)")
    mon.add_argument("--interval", type=float, default=1.0, help="Interval in seconds between samples")
    mon.add_argument("--log-csv", type=str, default=None, help="Append frames to CSV file")
    mon.add_argument("--log-jsonl", type=str, default=None, help="Append frames to JSONL file")

    rdm = sub.add_parser("read-dm", parents=[sub_common], help="Read Data Memory parameter by address, name, or Class:Subclass:Name")
    rdm.add_argument("identifier", type=str, help="Parameter identifier (e.g. 0x9278 or Protections:COV:Threshold)")

    wdm = sub.add_parser("write-dm", parents=[sub_common], help="Write Data Memory parameter inside CONFIG_UPDATE with backup/verify")
    wdm.add_argument("identifier", type=str, help="Parameter identifier")
    wdm.add_argument("value", type=str, help="New numeric or 0x... hex value")
    wdm.add_argument("--dry-run", action="store_true", help="Preview diff only without writing")
    wdm.add_argument("--no-verify", action="store_true", help="Skip readback verification")

    egg = sub.add_parser("export-gg", parents=[sub_common], help="Export full Data Memory RAM to BQStudio .gg.csv")
    egg.add_argument("output", type=str, help="Destination .gg.csv file path")

    igg = sub.add_parser("import-gg", parents=[sub_common], help="Diff or import a BQStudio .gg.csv file into Data Memory")
    igg.add_argument("input", type=str, help="Source .gg.csv file path")
    igg.add_argument("--dry-run", action="store_true", help="Diff only; do not apply changes")

    fets = sub.add_parser("fets", parents=[sub_common], help="Read FET status or control CHG/DSG/PCHG/PDSG FETs")
    fets.add_argument("--all-off", action="store_true", help="Issue ALL_FETS_OFF (0x0095)")
    fets.add_argument("--all-on", action="store_true", help="Issue ALL_FETS_ON (0x0096, requires --confirm)")
    fets.add_argument("--fet-en", choices=["on", "off"], default=None, help="Set ManufacturingStatus[FET_EN]")
    fets.add_argument("--confirm", action="store_true", help="Explicit confirmation for state-changing FET action")

    bal = sub.add_parser("balance", parents=[sub_common], help="Inspect or control cell balancing masks")
    bal.add_argument("--mask", type=_parse_int, default=None, help="16-bit CB_ACTIVE_CELLS mask (e.g. 0x0003)")
    bal.add_argument("--stop", action="store_true", help="Stop active cell balancing")
    bal.add_argument("--confirm", action="store_true", help="Explicit confirmation when activating cells")

    prot = sub.add_parser("protections", parents=[sub_common], help="Inspect Safety/PF/Alarm flags or clear alarms")
    prot.add_argument("--clear-alarms", action="store_true", help="Clear AlarmStatus bits (0x62)")

    cal = sub.add_parser("calibrate", parents=[sub_common], help="Run calibration preview or verified write")
    cal.add_argument("target", choices=["cell", "pack", "tos", "ld", "board-offset", "current", "temp"])
    cal.add_argument("--channel", type=str, default="1", help="Cell index (1..16) or temperature sensor name")
    cal.add_argument("--value", type=float, default=0.0, help="Reference meter value (mV, userV, mA, or degC)")
    cal.add_argument("--samples", type=int, default=10, help="Averaging sample count (default 10)")
    cal.add_argument("--interval-ms", type=float, default=100.0, help="Delay between calibration samples (ms)")
    cal.add_argument("--apply", action="store_true", help="Commit calibrated DM gain/offset (requires --allow-writes --confirm)")
    cal.add_argument("--confirm", action="store_true", help="Explicit confirmation flag")

    sub.add_parser("diagnostics", parents=[sub_common], help="Run full non-destructive device diagnostics")

    srv = sub.add_parser("serve", parents=[sub_common], help="Run FastAPI + WebSocket server")
    srv.add_argument("--host", type=str, default=None, help="Bind host (default from config: 127.0.0.1)")
    srv.add_argument("--port", type=int, default=None, help="Bind port (default from config: 8000)")

    return parser


def _print_obj(obj, *, as_json: bool) -> None:
    if as_json:
        print(json.dumps(obj, indent=2, default=str))
    else:
        print(json.dumps(obj, indent=2, default=str))


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    cfg = load_config(args.config)
    setup_logging(cfg.logging, enable_file_handlers=False)

    if args.command == "serve":
        import uvicorn
        from bms_backend.api import create_app

        if args.mock:
            cfg.i2c.use_mock = True
        if args.bus is not None:
            cfg.i2c.bus = args.bus
        if args.addr is not None:
            cfg.i2c.address = args.addr
        if args.crc:
            cfg.i2c.crc_enabled = True
        if args.allow_writes:
            cfg.safety.start_read_only = False

        app = create_app(config=cfg)
        uvicorn.run(
            app,
            host=args.host or cfg.api.host,
            port=args.port or cfg.api.port,
            log_level=cfg.logging.level.lower(),
        )
        return 0

    transport = _create_transport(args, cfg)
    device = BQ76952(
        transport,
        write_mode_enabled=bool(args.allow_writes),
        enforce_bounds=cfg.safety.enforce_user_bounds,
        poll_timeout_s=cfg.i2c.mac_poll_timeout_s,
    )

    try:
        info = device.connect()
        if args.command == "info":
            state = device.read_state_snapshot()
            payload = {"device_info": asdict(info), "device_state": asdict(state)}
            payload["device_state"]["security_state"] = state.security_state.value
            payload["device_state"]["operating_mode"] = state.operating_mode.value
            _print_obj(payload, as_json=args.json)
            return 0

        if args.command == "monitor":
            mon = MonitoringService(device, config=cfg.polling)
            logger = (
                TelemetryDataLogger(csv_path=args.log_csv, jsonl_path=args.log_jsonl)
                if (args.log_csv or args.log_jsonl)
                else None
            )
            count = 0
            try:
                while args.samples == 0 or count < args.samples:
                    frame = mon.poll_once(force_medium=True, force_slow=(count % 5 == 0))
                    if logger is not None:
                        logger.log_frame(frame)
                    if args.json:
                        print(json.dumps(frame.to_dict(), default=str))
                    else:
                        v = frame.voltages
                        c = frame.current
                        t = frame.temperatures
                        print(
                            f"[{frame.sequence}] Stack={v.stack_v:.2f}V "
                            f"Min/Max={v.min_cell_mv}/{v.max_cell_mv}mV "
                            f"I={c.cc2_ma:.1f}mA IntT={t.internal_c:.1f}C "
                            f"Faults={frame.protections.active_safety_faults}"
                        )
                    count += 1
                    if args.samples == 0 or count < args.samples:
                        time.sleep(args.interval)
            except KeyboardInterrupt:
                return 0
            return 0

        if args.command == "read-dm":
            dm = DataMemoryManager(device)
            res = dm.read_parameter(args.identifier)
            _print_obj(asdict(res), as_json=args.json)
            return 0

        if args.command == "write-dm":
            dm = DataMemoryManager(device)
            val = _parse_number(args.value)
            changes = dm.write_parameters(
                {args.identifier: val},
                dry_run=args.dry_run,
                verify=not args.no_verify,
            )
            _print_obj([asdict(c) for c in changes], as_json=args.json)
            return 0

        if args.command == "export-gg":
            cfg_mgr = ConfigurationManager(device, backup_dir=cfg.safety.backup_dir)
            out = cfg_mgr.export_gg_csv(args.output)
            _print_obj({"exported": str(out)}, as_json=args.json)
            return 0

        if args.command == "import-gg":
            cfg_mgr = ConfigurationManager(device, backup_dir=cfg.safety.backup_dir)
            res = cfg_mgr.import_gg_csv(args.input, dry_run=args.dry_run)
            res["diffs"] = [asdict(d) for d in res["diffs"]]
            _print_obj(res, as_json=args.json)
            return 0

        if args.command == "fets":
            fc = FETController(device)
            if args.all_off:
                snap = fc.all_fets_off()
            elif args.all_on:
                snap = fc.all_fets_on(confirm_hazardous=args.confirm)
            elif args.fet_en is not None:
                snap = fc.set_fet_enable(args.fet_en == "on", confirm=args.confirm)
            else:
                snap = fc.read_status()
            _print_obj(asdict(snap), as_json=args.json)
            return 0

        if args.command == "balance":
            bc = BalancingController(device)
            if args.stop:
                snap = bc.stop_balancing()
            elif args.mask is not None:
                snap = bc.set_active_cells(args.mask, confirm=args.confirm)
            else:
                snap = bc.read_status()
            _print_obj(asdict(snap), as_json=args.json)
            return 0

        if args.command == "protections":
            pm = ProtectionMonitor(device)
            if args.clear_alarms:
                pm.clear_alarms()
            _print_obj(asdict(pm.read_status()), as_json=args.json)
            return 0

        if args.command == "calibrate":
            cm = CalibrationManager(
                device,
                sample_count=args.samples,
                sample_interval_s=args.interval_ms / 1000.0,
            )
            if args.target == "cell":
                out = [
                    asdict(x)
                    for x in cm.calibrate_cells(
                        {int(args.channel): args.value},
                        apply=args.apply,
                        confirm=args.confirm,
                    )
                ]
            elif args.target in {"pack", "tos", "ld"}:
                out = asdict(
                    cm.calibrate_divider(
                        args.target.upper(),  # type: ignore[arg-type]
                        args.value,
                        apply=args.apply,
                        confirm=args.confirm,
                    )
                )
            elif args.target == "board-offset":
                out = asdict(
                    cm.calibrate_board_offset(
                        confirm_zero_current=args.confirm,
                        apply=args.apply,
                        confirm=args.confirm,
                    )
                )
            elif args.target == "current":
                out = [
                    asdict(x)
                    for x in cm.calibrate_current_gain(
                        args.value, apply=args.apply, confirm=args.confirm
                    )
                ]
            else:
                out = asdict(
                    cm.calibrate_temperature_offset(
                        args.channel,
                        args.value,
                        apply=args.apply,
                        confirm=args.confirm,
                    )
                )
            _print_obj(out, as_json=args.json)
            return 0

        if args.command == "diagnostics":
            dm_diag = DiagnosticManager(device)
            rep = dm_diag.run_diagnostics()
            data = asdict(rep)
            data["device_state"]["security_state"] = rep.device_state.security_state.value
            data["device_state"]["operating_mode"] = rep.device_state.operating_mode.value
            _print_obj(data, as_json=args.json)
            return 0

        return 1
    finally:
        device.close()


if __name__ == "__main__":
    sys.exit(main())
