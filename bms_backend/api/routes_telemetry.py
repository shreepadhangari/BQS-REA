"""Read-only telemetry and health REST endpoints."""

from __future__ import annotations

from dataclasses import asdict
from typing import Optional

from fastapi import APIRouter, Depends, Query

from bms_backend.api.dependencies import (
    BMSAppContainer,
    get_bms_container,
    run_bms_blocking,
)

router = APIRouter(prefix="/api/v1", tags=["telemetry"])


@router.get("/health")
async def health_check(container: BMSAppContainer = Depends(get_bms_container)):
    stats = container.transport.get_stats()
    latest = container.monitoring.get_latest()
    return {
        "status": "ok" if container.transport.is_open else "disconnected",
        "address_hex": f"0x{container.transport.address:02X}",
        "crc_enabled": container.transport.crc_enabled,
        "write_mode_enabled": container.device.write_mode_enabled,
        "latest_sequence": latest.sequence if latest else None,
        "transport_stats": asdict(stats),
    }


@router.get("/device/info")
async def get_device_info(container: BMSAppContainer = Depends(get_bms_container)):
    info = await run_bms_blocking(container.device.read_device_info)
    return asdict(info)


@router.get("/device/state")
async def get_device_state(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.device.read_state_snapshot)
    data = asdict(snap)
    data["security_state"] = snap.security_state.value
    data["operating_mode"] = snap.operating_mode.value
    return data


@router.get("/telemetry")
async def get_full_telemetry(
    live: bool = Query(default=False, description="Force immediate fresh poll"),
    container: BMSAppContainer = Depends(get_bms_container),
):
    if live or container.monitoring.get_latest() is None:
        frame = await run_bms_blocking(
            container.monitoring.poll_once, force_medium=True, force_slow=True
        )
    else:
        frame = container.monitoring.get_latest(max_age_s=5.0)
    return frame.to_dict()


@router.get("/telemetry/voltages")
async def get_voltages(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.monitoring.voltages.read)
    return asdict(snap)


@router.get("/telemetry/current")
async def get_current(
    include_dastatus: bool = Query(default=True),
    container: BMSAppContainer = Depends(get_bms_container),
):
    snap = await run_bms_blocking(
        container.monitoring.current.read, include_dastatus=include_dastatus
    )
    return asdict(snap)


@router.get("/telemetry/temperatures")
async def get_temperatures(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.monitoring.temperatures.read)
    return asdict(snap)


@router.get("/telemetry/protections")
async def get_protections(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.protections.read_status)
    return asdict(snap)


@router.get("/telemetry/balancing")
async def get_balancing(container: BMSAppContainer = Depends(get_bms_container)):
    snap = await run_bms_blocking(container.balancing.read_status)
    return asdict(snap)
