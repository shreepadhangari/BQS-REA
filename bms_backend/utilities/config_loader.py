"""YAML + environment configuration loader for BQ76952 BMS backend."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal, Optional

import yaml
from pydantic import BaseModel, Field

DEFAULT_CONFIG_PATH = Path(__file__).resolve().parents[2] / "config" / "default.yaml"


class I2CConfig(BaseModel):
    bus: int = Field(default=1, ge=0)
    address: int = Field(default=0x08, ge=0x03, le=0x77)
    crc_enabled: bool = False
    use_mock: bool = False
    max_read_retries: int = Field(default=2, ge=0, le=5)
    retry_base_delay_s: float = Field(default=0.005, ge=0.0)
    mac_poll_timeout_s: float = Field(default=0.1, gt=0.0)
    mac_poll_interval_s: float = Field(default=0.002, gt=0.0)


class PollingConfig(BaseModel):
    fast_interval_s: float = Field(default=0.25, gt=0.02)
    medium_interval_s: float = Field(default=1.0, gt=0.05)
    slow_interval_s: float = Field(default=5.0, gt=0.1)
    cell_count: int = Field(default=16, ge=3, le=16)
    bqstudio_temp_zero: bool = False
    enable_soc_estimator: bool = False
    nominal_capacity_mah: float = Field(default=5000.0, gt=0.0)


class LoggingConfig(BaseModel):
    level: Literal["DEBUG", "INFO", "WARNING", "ERROR"] = "INFO"
    log_dir: str = "logs"
    telemetry_csv_path: str = "logs/bq76952_telemetry.csv"
    telemetry_jsonl_path: str = "logs/bq76952_telemetry.jsonl"
    comm_log_path: str = "logs/bq76952_comm.log"
    audit_log_path: str = "logs/bq76952_audit.log"
    rotate_max_bytes: int = Field(default=5_000_000, ge=1024)
    rotate_backup_count: int = Field(default=5, ge=1)


class SafetyConfig(BaseModel):
    start_read_only: bool = True
    require_confirm_for_hazardous_commands: bool = True
    require_confirm_for_otp: bool = True
    backup_before_dm_write: bool = True
    backup_dir: str = "backups"
    enforce_user_bounds: bool = True


class APIConfig(BaseModel):
    host: str = "127.0.0.1"
    port: int = Field(default=8000, ge=1, le=65535)
    api_token: Optional[str] = None
    require_auth_for_writes: bool = True
    cors_origins: list[str] = Field(
        default_factory=lambda: ["http://127.0.0.1:3000", "http://localhost:3000"]
    )


class AppConfig(BaseModel):
    i2c: I2CConfig = Field(default_factory=I2CConfig)
    polling: PollingConfig = Field(default_factory=PollingConfig)
    logging: LoggingConfig = Field(default_factory=LoggingConfig)
    safety: SafetyConfig = Field(default_factory=SafetyConfig)
    api: APIConfig = Field(default_factory=APIConfig)


def load_config(path: Optional[str | Path] = None) -> AppConfig:
    """Load YAML configuration and apply BMS_* environment variable overrides."""
    raw: dict = {}
    chosen = Path(path) if path is not None else (
        Path(os.environ["BMS_CONFIG_PATH"])
        if "BMS_CONFIG_PATH" in os.environ
        else DEFAULT_CONFIG_PATH
    )
    if chosen.exists():
        with chosen.open("r", encoding="utf-8") as fh:
            loaded = yaml.safe_load(fh)
            if isinstance(loaded, dict):
                raw = loaded

    cfg = AppConfig.model_validate(raw)

    # Explicit environment overrides for deployment
    if "BMS_I2C_BUS" in os.environ:
        cfg.i2c.bus = int(os.environ["BMS_I2C_BUS"])
    if "BMS_I2C_ADDR" in os.environ:
        cfg.i2c.address = int(os.environ["BMS_I2C_ADDR"], 0)
    if "BMS_USE_MOCK" in os.environ:
        cfg.i2c.use_mock = os.environ["BMS_USE_MOCK"].lower() in {"1", "true", "yes"}
    if "BMS_CRC_ENABLED" in os.environ:
        cfg.i2c.crc_enabled = os.environ["BMS_CRC_ENABLED"].lower() in {"1", "true", "yes"}
    if "BMS_API_TOKEN" in os.environ:
        cfg.api.api_token = os.environ["BMS_API_TOKEN"]
    if "BMS_API_HOST" in os.environ:
        cfg.api.host = os.environ["BMS_API_HOST"]
    if "BMS_API_PORT" in os.environ:
        cfg.api.port = int(os.environ["BMS_API_PORT"])

    return cfg
