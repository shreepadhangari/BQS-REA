"""Authenticated calibration REST routes."""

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
    CalibrateBoardOffsetRequest,
    CalibrateCellsRequest,
    CalibrateCurrentGainRequest,
    CalibrateDividerRequest,
    CalibrateTemperatureRequest,
)

router = APIRouter(
    prefix="/api/v1/calibration",
    tags=["calibration"],
    dependencies=[Depends(require_write_auth)],
)


@router.post("/cells")
async def calibrate_cells(
    body: CalibrateCellsRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.calibration_mgr.calibrate_cells,
        body.targets_mv,
        apply=body.apply,
        confirm=body.confirm,
    )
    return {"results": [asdict(r) for r in res]}


@router.post("/divider")
async def calibrate_divider(
    body: CalibrateDividerRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.calibration_mgr.calibrate_divider,
        body.channel,
        body.target_userv,
        apply=body.apply,
        confirm=body.confirm,
    )
    return asdict(res)


@router.post("/board-offset")
async def calibrate_board_offset(
    body: CalibrateBoardOffsetRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.calibration_mgr.calibrate_board_offset,
        confirm_zero_current=body.confirm_zero_current,
        apply=body.apply,
        confirm=body.confirm,
    )
    return asdict(res)


@router.post("/current-gain")
async def calibrate_current_gain(
    body: CalibrateCurrentGainRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.calibration_mgr.calibrate_current_gain,
        body.target_ma,
        apply=body.apply,
        confirm=body.confirm,
    )
    return {"results": [asdict(r) for r in res]}


@router.post("/temperature-offset")
async def calibrate_temperature_offset(
    body: CalibrateTemperatureRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.calibration_mgr.calibrate_temperature_offset,
        body.sensor,
        body.target_c,
        apply=body.apply,
        confirm=body.confirm,
    )
    return asdict(res)
