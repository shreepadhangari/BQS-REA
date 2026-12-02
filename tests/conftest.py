"""Pytest fixtures and dependency-free ASGI HTTP/WebSocket test helpers."""

from __future__ import annotations

import asyncio
import json
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any, Optional

import pytest

from bms_backend.bms import MonitoringService
from bms_backend.device import BQ76952
from bms_backend.transport import MockDeviceState, MockFaultConfig, MockI2CTransport


@pytest.fixture
def mock_state() -> MockDeviceState:
    return MockDeviceState()


@pytest.fixture
def mock_faults() -> MockFaultConfig:
    return MockFaultConfig()


@pytest.fixture
def mock_transport(
    mock_state: MockDeviceState, mock_faults: MockFaultConfig
) -> MockI2CTransport:
    t = MockI2CTransport(address=0x08, crc_enabled=False, state=mock_state, faults=mock_faults)
    t.open()
    yield t
    t.close()


@pytest.fixture
def crc_transport(
    mock_state: MockDeviceState, mock_faults: MockFaultConfig
) -> MockI2CTransport:
    t = MockI2CTransport(address=0x08, crc_enabled=True, state=mock_state, faults=mock_faults)
    t.open()
    yield t
    t.close()


@pytest.fixture
def ro_device(mock_transport: MockI2CTransport) -> BQ76952:
    return BQ76952(mock_transport, write_mode_enabled=False)


@pytest.fixture
def rw_device(mock_transport: MockI2CTransport) -> BQ76952:
    return BQ76952(mock_transport, write_mode_enabled=True)


@pytest.fixture
def sample_gg_csv_path() -> Path:
    return Path(__file__).resolve().parent / "fixtures" / "sample_bq76952.gg.csv"


class ASGIResponse:
    def __init__(self, status_code: int, headers: dict[str, str], body: bytes) -> None:
        self.status_code = status_code
        self.headers = headers
        self.body = body

    def json(self) -> Any:
        return json.loads(self.body.decode("utf-8"))

    @property
    def text(self) -> str:
        return self.body.decode("utf-8")


async def asgi_request(
    app: Any,
    method: str,
    path: str,
    *,
    json_body: Any = None,
    headers: Optional[dict[str, str]] = None,
) -> ASGIResponse:
    """Invoke a FastAPI/Starlette ASGI app cleanly in-process without httpx."""
    raw_path, _, query_str = path.partition("?")
    body_bytes = b""
    req_headers: list[tuple[bytes, bytes]] = [(b"host", b"testserver")]
    if json_body is not None:
        body_bytes = json.dumps(json_body).encode("utf-8")
        req_headers.append((b"content-type", b"application/json"))
        req_headers.append((b"content-length", str(len(body_bytes)).encode("ascii")))
    if headers:
        for k, v in headers.items():
            req_headers.append((k.lower().encode("latin-1"), v.encode("latin-1")))

    scope = {
        "type": "http",
        "asgi": {"version": "3.0"},
        "http_version": "1.1",
        "method": method.upper(),
        "scheme": "http",
        "path": raw_path,
        "raw_path": raw_path.encode("latin-1"),
        "query_string": query_str.encode("latin-1"),
        "headers": req_headers,
        "client": ("127.0.0.1", 50000),
        "server": ("127.0.0.1", 8000),
        "state": getattr(app, "state", {}),
    }

    sent_once = False

    async def receive():
        nonlocal sent_once
        if not sent_once:
            sent_once = True
            return {"type": "http.request", "body": body_bytes, "more_body": False}
        return {"type": "http.disconnect"}

    status_code = 500
    resp_headers: dict[str, str] = {}
    resp_chunks: list[bytes] = []

    async def send(message: dict[str, Any]) -> None:
        nonlocal status_code
        if message["type"] == "http.response.start":
            status_code = int(message["status"])
            for k, v in message.get("headers", []):
                resp_headers[k.decode("latin-1").lower()] = v.decode("latin-1")
        elif message["type"] == "http.response.body":
            resp_chunks.append(message.get("body", b""))

    await app(scope, receive, send)
    return ASGIResponse(status_code, resp_headers, b"".join(resp_chunks))


@asynccontextmanager
async def asgi_lifespan(app: Any):
    """Run FastAPI ASGI lifespan startup and shutdown cleanly."""
    in_q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
    out_q: asyncio.Queue[dict[str, Any]] = asyncio.Queue()

    async def receive():
        return await in_q.get()

    async def send(msg: dict[str, Any]):
        await out_q.put(msg)

    scope = {"type": "lifespan", "asgi": {"version": "3.0"}}
    task = asyncio.create_task(app(scope, receive, send))
    await in_q.put({"type": "lifespan.startup"})
    msg = await out_q.get()
    assert msg["type"] == "lifespan.startup.complete", msg
    try:
        yield
    finally:
        await in_q.put({"type": "lifespan.shutdown"})
        msg_end = await out_q.get()
        assert msg_end["type"] == "lifespan.shutdown.complete", msg_end
        await task
