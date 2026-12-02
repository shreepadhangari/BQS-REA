"""FastAPI REST & WebSocket API package for BQ76952 BMS backend."""

from bms_backend.api.app import build_transport_from_config, create_app

__all__ = ["build_transport_from_config", "create_app"]
