"""Demonstrates FET status inspection, fault decoding, and gated FET control."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from bms_backend.bms import FETController, ProtectionMonitor
from bms_backend.device import BQ76952
from bms_backend.transport import I2CTransport, MockI2CTransport


def main() -> int:
    parser = argparse.ArgumentParser(description="BQ76952 protection and FET control demo.")
    parser.add_argument("--mock", action="store_true")
    parser.add_argument("--toggle-fets", action="store_true")
    args = parser.parse_args()

    transport = MockI2CTransport() if args.mock else I2CTransport(bus=1, address=0x08)
    device = BQ76952(transport, write_mode_enabled=args.toggle_fets)
    device.connect()
    try:
        prot = ProtectionMonitor(device)
        fets = FETController(device)

        p_snap = prot.read_status()
        f_snap = fets.read_status()
        print("Safety Faults:", p_snap.active_safety_faults)
        print("PF Faults:", p_snap.active_pf_faults)
        print("Alarm Status:", p_snap.alarm_status.active_flags)
        print(f"FETs: CHG={f_snap.chg_fet_on} DSG={f_snap.dsg_fet_on} FET_EN={f_snap.fet_en}")

        if args.toggle_fets:
            off_snap = fets.all_fets_off()
            print(f"After ALL_FETS_OFF: CHG={off_snap.chg_fet_on} DSG={off_snap.dsg_fet_on}")
            on_snap = fets.all_fets_on(confirm_hazardous=True)
            print(f"After ALL_FETS_ON: CHG={on_snap.chg_fet_on} DSG={on_snap.dsg_fet_on}")
    finally:
        device.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
