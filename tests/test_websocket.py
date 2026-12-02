"""Integration test for non-blocking WebSocket live telemetry broadcast."""

from __future__ import annotations

import asyncio
import json

from bms_backend.api import create_app
from bms_backend.transport import MockI2CTransport
from bms_backend.utilities.config_loader import AppConfig
from tests.conftest import asgi_lifespan


def test_websocket_streams_live_telemetry_frames():
    async def _run():
        cfg = AppConfig()
        cfg.i2c.use_mock = True
        cfg.polling.fast_interval_s = 0.05
        app = create_app(
            config=cfg,
            transport=MockI2CTransport(),
            start_poller=True,
        )

        async with asgi_lifespan(app):
            in_q: asyncio.Queue = asyncio.Queue()
            out_q: asyncio.Queue = asyncio.Queue()
            await in_q.put({"type": "websocket.connect"})

            scope = {
                "type": "websocket",
                "asgi": {"version": "3.0"},
                "path": "/ws/telemetry",
                "raw_path": b"/ws/telemetry",
                "query_string": b"",
                "headers": [],
                "scheme": "ws",
                "client": ("127.0.0.1", 50001),
                "server": ("127.0.0.1", 8000),
                "state": app.state,
            }

            async def receive():
                return await in_q.get()

            async def send(msg):
                await out_q.put(msg)

            ws_task = asyncio.create_task(app(scope, receive, send))
            first = await asyncio.wait_for(out_q.get(), timeout=2.0)
            assert first["type"] == "websocket.accept"

            frame1_msg = await asyncio.wait_for(out_q.get(), timeout=2.0)
            assert frame1_msg["type"] == "websocket.send"
            frame1 = json.loads(frame1_msg["text"])
            assert "voltages" in frame1 and len(frame1["voltages"]["cells_mv"]) == 16

            frame2_msg = await asyncio.wait_for(out_q.get(), timeout=2.0)
            frame2 = json.loads(frame2_msg["text"])
            assert frame2["sequence"] >= frame1["sequence"]

            await in_q.put({"type": "websocket.disconnect", "code": 1000})
            await asyncio.wait_for(ws_task, timeout=2.0)

    asyncio.run(_run())
