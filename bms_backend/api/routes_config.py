"""Data Memory and BQStudio .gg.csv configuration REST routes."""

from __future__ import annotations

import tempfile
from dataclasses import asdict
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, Query

from bms_backend.api.auth import require_write_auth
from bms_backend.api.dependencies import (
    BMSAppContainer,
    get_bms_container,
    run_bms_blocking,
)
from bms_backend.api.schemas import DataMemoryUpdateRequest, GGCSVImportRequest

router = APIRouter(prefix="/api/v1/config", tags=["configuration"])


@router.get("/parameters")
async def list_parameters(
    param_class: Optional[str] = Query(default=None),
    subclass: Optional[str] = Query(default=None),
    q: Optional[str] = Query(default=None),
    container: BMSAppContainer = Depends(get_bms_container),
):
    items = container.data_memory_mgr.list_parameters(
        param_class=param_class, subclass=subclass, query=q
    )
    return {
        "count": len(items),
        "parameters": [
            {
                "address_hex": f"0x{p.address:04X}",
                "class": p.param_class,
                "subclass": p.subclass,
                "name": p.name,
                "type": p.data_type,
                "unit": p.unit,
                "default": p.default,
                "min": p.min_value,
                "max": p.max_value,
                "writable": p.writable,
            }
            for p in items
        ],
    }


@router.get("/parameter/{identifier}")
async def read_parameter(
    identifier: str,
    param_class: Optional[str] = Query(default=None),
    subclass: Optional[str] = Query(default=None),
    container: BMSAppContainer = Depends(get_bms_container),
):
    res = await run_bms_blocking(
        container.data_memory_mgr.read_parameter,
        identifier,
        param_class=param_class,
        subclass=subclass,
    )
    return asdict(res)


@router.post("/parameters", dependencies=[Depends(require_write_auth)])
async def update_parameters(
    body: DataMemoryUpdateRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    changes = await run_bms_blocking(
        container.data_memory_mgr.write_parameters,
        body.updates,
        dry_run=body.dry_run,
        verify=body.verify,
        force_bounds_override=body.force_bounds_override,
    )
    return {"dry_run": body.dry_run, "changes": [asdict(c) for c in changes]}


@router.get("/export-gg-csv")
async def export_gg_csv(container: BMSAppContainer = Depends(get_bms_container)):
    text = await run_bms_blocking(container.config_mgr.render_gg_csv_text)
    return {"format": "gg.csv", "csv_text": text}


@router.post("/import-gg-csv", dependencies=[Depends(require_write_auth)])
async def import_gg_csv(
    body: GGCSVImportRequest,
    container: BMSAppContainer = Depends(get_bms_container),
):
    def _run():
        with tempfile.NamedTemporaryFile(
            "w", suffix=".gg.csv", delete=False, encoding="utf-8"
        ) as tmp:
            tmp.write(body.csv_text)
            tmp_path = Path(tmp.name)
        try:
            res = container.config_mgr.import_gg_csv(
                tmp_path,
                dry_run=body.dry_run,
                create_backup=body.create_backup,
                verify=body.verify,
            )
            res["diffs"] = [asdict(d) for d in res["diffs"]]
            return res
        finally:
            tmp_path.unlink(missing_ok=True)

    return await run_bms_blocking(_run)
