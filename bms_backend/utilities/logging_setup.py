"""Structured logging and audit logger setup for BMS backend."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Optional

from bms_backend.utilities.config_loader import LoggingConfig

AUDIT_LOGGER_NAME = "bms_backend.audit"
COMM_LOGGER_NAME = "bms_backend.comm"


def setup_logging(
    cfg: Optional[LoggingConfig] = None,
    *,
    enable_file_handlers: bool = False,
) -> logging.Logger:
    """Configure application, communication, and audit loggers cleanly."""
    config = cfg or LoggingConfig()
    level = getattr(logging, config.level.upper(), logging.INFO)

    root_pkg = logging.getLogger("bms_backend")
    root_pkg.setLevel(level)

    fmt = logging.Formatter(
        "%(asctime)s.%(msecs)03d [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%dT%H:%M:%S",
    )

    if not any(isinstance(h, logging.StreamHandler) for h in root_pkg.handlers):
        stream = logging.StreamHandler()
        stream.setLevel(level)
        stream.setFormatter(fmt)
        root_pkg.addHandler(stream)

    if enable_file_handlers:
        _attach_rotating_handler(
            logging.getLogger(COMM_LOGGER_NAME),
            Path(config.comm_log_path),
            level,
            fmt,
            config.rotate_max_bytes,
            config.rotate_backup_count,
        )
        _attach_rotating_handler(
            logging.getLogger(AUDIT_LOGGER_NAME),
            Path(config.audit_log_path),
            logging.INFO,
            fmt,
            config.rotate_max_bytes,
            config.rotate_backup_count,
        )

    return root_pkg


def _attach_rotating_handler(
    logger: logging.Logger,
    path: Path,
    level: int,
    formatter: logging.Formatter,
    max_bytes: int,
    backup_count: int,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    resolved = str(path.resolve())
    for handler in logger.handlers:
        if isinstance(handler, RotatingFileHandler) and handler.baseFilename == resolved:
            return
    handler = RotatingFileHandler(
        resolved,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    handler.setLevel(level)
    handler.setFormatter(formatter)
    logger.addHandler(handler)
    logger.setLevel(level)
