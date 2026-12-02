"""Diagnostics, fault snapshots, and strictly double-gated OTP REST routes."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends

from bms_backend.api.auth import require_write_auth
from bms_backend.api.dependencies import (
    BMSAppContainer,
    get_bms_container,
    run_bms_blocking,
)
from bms_backend.api.schemas import OTPWriteRequest

router = APIRouter(prefix="/api/v1/diagnostics", tags=["diagnostics"])


@router.get("")
async def get_diagnostics(container: BMSAppContainer = Depends(get_bms_container)):
    report = await run_bms_blocking(container.diagnostics_mgr.run_diagnostics)
    data = asdict(report)
    data["device_state"]["security_state"] = report.device_state.security_state.value
    data["device_state"]["operating_mode"] = report.device_state.operating_mode.value
    return data


@router.get("/snapshots")
async def get_fault_snapshots(container: BMSAppContainer = Depends(get_bms_container)):
    snaps = await run_bms_blocking(container.protections.read_fault_snapshots)
    saved_pf = await run_bms_blocking(container.protections.read_saved_pf_status)
    return {"voltage_snapshots": asdict(snaps), "saved_pf_status": saved_pf}


@router.post("/otp-check", dependencies=[Depends(require_write_auth)])
async def otp_write_check(container: BMSAppContainer = Depends(get_bms_container)):
    return await run_bms_blocking(container.diagnostics_mgr.check_otp_readiness)


@router.post("/otp-write", dependencies=[Depends(require_write_auth)])
async def otp_write(
    body: OTPWriteRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    def _do_otp():
        with container.device.config_update():
            res = container.device.write_otp(
                confirm_hazardous=body.confirm_hazardous,
                confirm_irreversible_otp=body.confirm_irreversible_otp,
            )
            return asdict(res)

    return await run_bms_blocking(_do_otp)
