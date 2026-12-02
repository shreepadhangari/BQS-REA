"""FastAPI ASGI server entrypoint for BQ76952 Raspberry Pi / Linux backend."""

from __future__ import annotations

import uvicorn

from bms_backend.api import create_app
from bms_backend.utilities import load_config

config = load_config()
app = create_app(config=config, enable_file_logging=True)


def run() -> None:
    uvicorn.run(
        app,
        host=config.api.host,
        port=config.api.port,
        log_level=config.logging.level.lower(),
    )


if __name__ == "__main__":
    run()
