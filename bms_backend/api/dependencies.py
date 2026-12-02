"""FastAPI dependency container, lifecycle wiring, and BMS error HTTP mapping."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, TypeVar

from fastapi import HTTPException, Request, status
from starlette.concurrency import run_in_threadpool

from bms_backend.api.auth import APITokenAuth
from bms_backend.api.websocket import TelemetryBroadcaster
from bms_backend.bms.balancing_controller import BalancingController
from bms_backend.bms.calibration_manager import CalibrationManager
from bms_backend.bms.configuration_manager import ConfigurationManager
from bms_backend.bms.data_logger import TelemetryDataLogger
from bms_backend.bms.data_memory_manager import DataMemoryManager
from bms_backend.bms.diagnostic_manager import DiagnosticManager
from bms_backend.bms.fet_controller import FETController
from bms_backend.bms.monitoring_service import MonitoringService
from bms_backend.bms.protection_monitor import ProtectionMonitor
from bms_backend.device.bq76952 import BQ76952
from bms_backend.exceptions import (
    BMSTransportError,
    ConfigUpdateError,
    SafetyLockError,
    VerificationError,
)
from bms_backend.transport.base import BaseI2CTransport
from bms_backend.utilities.config_loader import AppConfig

T = TypeVar("T")


@dataclass
class BMSAppContainer:
    """Shared backend container stored on ``app.state.bms``."""

    config: AppConfig
    transport: BaseI2CTransport
    device: BQ76952
    monitoring: MonitoringService
    fets: FETController
    balancing: BalancingController
    protections: ProtectionMonitor
    data_memory_mgr: DataMemoryManager
    config_mgr: ConfigurationManager
    calibration_mgr: CalibrationManager
    diagnostics_mgr: DiagnosticManager
    data_logger: TelemetryDataLogger
    broadcaster: TelemetryBroadcaster
    auth: APITokenAuth


def get_bms_container(request: Request) -> BMSAppContainer:
    return request.app.state.bms


async def run_bms_blocking(fn: Callable[..., T], *args, **kwargs) -> T:
    """Execute blocking serialized I2C work in a worker thread with standard HTTP error mapping."""
    try:
        return await run_in_threadpool(fn, *args, **kwargs)
    except SafetyLockError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except (ConfigUpdateError, VerificationError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except BMSTransportError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)
        ) from exc
