"""FastAPI application factory with hardware/mock transport lifespan and safety wiring."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import Optional

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from bms_backend.api.auth import APITokenAuth
from bms_backend.api.dependencies import BMSAppContainer
from bms_backend.api.routes_calibration import router as calibration_router
from bms_backend.api.routes_config import router as config_router
from bms_backend.api.routes_control import router as control_router
from bms_backend.api.routes_diagnostics import router as diagnostics_router
from bms_backend.api.routes_telemetry import router as telemetry_router
from bms_backend.api.websocket import TelemetryBroadcaster
from bms_backend.api.websocket import router as ws_router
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
from bms_backend.transport.base import BaseI2CTransport, RetryPolicy
from bms_backend.transport.i2c_transport import I2CTransport
from bms_backend.transport.mock_transport import MockI2CTransport
from bms_backend.utilities.config_loader import AppConfig, load_config
from bms_backend.utilities.logging_setup import setup_logging


def build_transport_from_config(cfg: AppConfig) -> BaseI2CTransport:
    """Create hardware Linux I2CTransport or MockI2CTransport ONLY as configured."""
    if cfg.i2c.use_mock:
        return MockI2CTransport(
            address=cfg.i2c.address,
            crc_enabled=cfg.i2c.crc_enabled,
        )
    return I2CTransport(
        bus=cfg.i2c.bus,
        address=cfg.i2c.address,
        crc_enabled=cfg.i2c.crc_enabled,
        retry_policy=RetryPolicy(
            max_read_retries=cfg.i2c.max_read_retries,
            base_delay_s=cfg.i2c.retry_base_delay_s,
        ),
    )


def create_app(
    *,
    config: Optional[AppConfig] = None,
    transport: Optional[BaseI2CTransport] = None,
    start_poller: bool = True,
    enable_file_logging: bool = False,
    calibration_interval_s: float = 0.1,
) -> FastAPI:
    """Create configured FastAPI application for the BQ76952 backend."""
    cfg = config or load_config()
    setup_logging(cfg.logging, enable_file_handlers=enable_file_logging)

    chosen_transport = transport or build_transport_from_config(cfg)
    device = BQ76952(
        chosen_transport,
        write_mode_enabled=not cfg.safety.start_read_only,
        enforce_bounds=cfg.safety.enforce_user_bounds,
        poll_timeout_s=cfg.i2c.mac_poll_timeout_s,
    )
    monitoring = MonitoringService(device, config=cfg.polling)
    fets = FETController(device)
    balancing = BalancingController(device)
    protections = ProtectionMonitor(device)
    dm_mgr = DataMemoryManager(device)
    cfg_mgr = ConfigurationManager(device, backup_dir=cfg.safety.backup_dir)
    cal_mgr = CalibrationManager(device, sample_interval_s=calibration_interval_s)
    diag_mgr = DiagnosticManager(device)
    data_logger = TelemetryDataLogger(
        csv_path=cfg.logging.telemetry_csv_path if enable_file_logging else None,
        jsonl_path=cfg.logging.telemetry_jsonl_path if enable_file_logging else None,
        max_bytes=cfg.logging.rotate_max_bytes,
        backup_count=cfg.logging.rotate_backup_count,
    )
    broadcaster = TelemetryBroadcaster()
    auth = APITokenAuth(
        cfg.api.api_token, require_auth_for_writes=cfg.api.require_auth_for_writes
    )

    container = BMSAppContainer(
        config=cfg,
        transport=chosen_transport,
        device=device,
        monitoring=monitoring,
        fets=fets,
        balancing=balancing,
        protections=protections,
        data_memory_mgr=dm_mgr,
        config_mgr=cfg_mgr,
        calibration_mgr=cal_mgr,
        diagnostics_mgr=diag_mgr,
        data_logger=data_logger,
        broadcaster=broadcaster,
        auth=auth,
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        broadcaster.bind_loop(asyncio.get_running_loop())
        monitoring.subscribe(broadcaster.publish_frame)
        if enable_file_logging:
            monitoring.subscribe(data_logger.log_frame)
        device.connect()
        if start_poller:
            monitoring.start()
        try:
            yield
        finally:
            if start_poller:
                monitoring.stop()
            monitoring.unsubscribe(broadcaster.publish_frame)
            if enable_file_logging:
                monitoring.unsubscribe(data_logger.log_frame)
            device.close()

    app = FastAPI(
        title="BQ76952 BMS Backend API",
        version="0.1.0",
        description="Native Linux/Raspberry Pi TI BQStudio-equivalent backend for BQ76952 EVM.",
        lifespan=lifespan,
    )
    app.state.bms = container

    app.add_middleware(
        CORSMiddleware,
        allow_origins=cfg.api.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST"],
        allow_headers=["Authorization", "Content-Type", "X-BMS-Token"],
    )

    app.include_router(telemetry_router)
    app.include_router(control_router)
    app.include_router(config_router)
    app.include_router(calibration_router)
    app.include_router(diagnostics_router)
    app.include_router(ws_router)
    return app
