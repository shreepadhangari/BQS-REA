"""Authenticated control routes: write gating, FET control, balancing, power modes."""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends

from bms_backend.api.auth import require_write_auth
from bms_backend.api.dependencies import (
    BMSAppContainer,
    get_bms_container,
    run_bms_blocking,
)
from bms_backend.api.schemas import (
    BalancingRequest,
    ConfirmActionRequest,
    FETEnableRequest,
    FETOverrideRequest,
    FETTestRequest,
    LatchRecoverRequest,
    PowerModeRequest,
    SecurityTransitionRequest,
    WriteModeRequest,
)

router = APIRouter(
    prefix="/api/v1/control",
    tags=["control"],
    dependencies=[Depends(require_write_auth)],
)


@router.post("/write-mode")
async def set_write_mode(
    body: WriteModeRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    await run_bms_blocking(
        container.device.enable_write_mode, body.enabled, reason=body.reason
    )
    return {"write_mode_enabled": container.device.write_mode_enabled}


@router.post("/security")
async def transition_security(
    body: SecurityTransitionRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    if body.action == "UNSEAL":
        state = await run_bms_blocking(
            container.device.unseal,
            body.key_step1 if body.key_step1 is not None else 0x0414,
            body.key_step2 if body.key_step2 is not None else 0x3672,
        )
    elif body.action == "FULLACCESS":
        state = await run_bms_blocking(
            container.device.full_access,
            body.key_step1 if body.key_step1 is not None else 0xFFFF,
            body.key_step2 if body.key_step2 is not None else 0xFFFF,
        )
    else:
        state = await run_bms_blocking(
            container.device.seal, confirm=body.confirm_hazardous
        )
    return {"security_state": state.value}


@router.post("/fets/enable")
async def set_fet_enable(
    body: FETEnableRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.fets.set_fet_enable, body.enabled, confirm=body.confirm
    )
    return asdict(snap)


@router.post("/fets/all-off")
async def all_fets_off(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.fets.all_fets_off)
    return asdict(snap)


@router.post("/fets/all-on")
async def all_fets_on(
    body: ConfirmActionRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.fets.all_fets_on, confirm_hazardous=body.confirm_hazardous
    )
    return asdict(snap)


@router.post("/fets/override")
async def override_fets(
    body: FETOverrideRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.fets.set_fet_control_override,
        dsg_off=body.dsg_off,
        pdsg_off=body.pdsg_off,
        chg_off=body.chg_off,
        pchg_off=body.pchg_off,
        confirm=body.confirm,
    )
    return asdict(snap)


@router.post("/fets/test")
async def test_fets(
    body: FETTestRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.fets.toggle_fet_test,
        body.target,
        confirm_hazardous=body.confirm_hazardous,
    )
    return asdict(snap)


@router.post("/balancing")
async def set_balancing(
    body: BalancingRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.balancing.set_active_cells,
        body.cell_mask,
        confirm=body.confirm,
    )
    return asdict(snap)


@router.post("/balancing/stop")
async def stop_balancing(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.balancing.stop_balancing)
    return asdict(snap)


@router.post("/power-mode")
async def set_power_mode(
    body: PowerModeRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    dev = container.device
    if body.mode == "SLEEP_ENABLE":
        await run_bms_blocking(dev.enter_sleep)
    elif body.mode == "SLEEP_DISABLE":
        await run_bms_blocking(dev.exit_sleep)
    elif body.mode == "DEEPSLEEP":
        await run_bms_blocking(
            dev.enter_deepsleep, confirm_hazardous=body.confirm_hazardous
        )
    elif body.mode == "EXIT_DEEPSLEEP":
        await run_bms_blocking(dev.exit_deepsleep)
    elif body.mode == "SHUTDOWN":
        await run_bms_blocking(dev.shutdown, confirm_hazardous=body.confirm_hazardous)
    elif body.mode == "RESET":
        await run_bms_blocking(dev.reset_device, confirm_hazardous=body.confirm_hazardous)
    return {"mode_requested": body.mode, "ok": True}


@router.post("/protections/clear-alarms")
async def clear_alarms(
    mask: int = 0xFFFF,
    container: BMSAppContainer = Depends(get_bms_container),
):
    await run_bms_blocking(container.protections.clear_alarms, mask)
    return {"cleared_mask": f"0x{mask & 0xFFFF:04X}", "ok": True}


@router.post("/protections/recover-latch")
async def recover_latch(
    body: LatchRecoverRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.protections.recover_latch, body.latch, confirm=body.confirm
    )
    return asdict(snap)


@router.post("/protections/pf-reset")
async def reset_pf(
    body: ConfirmActionRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.protections.reset_permanent_fail,
        confirm_hazardous=body.confirm_hazardous,
    )
    return asdict(snap)
