"""Non-blocking WebSocket broadcaster fed by MonitoringService subscriber events."""

from __future__ import annotations

import asyncio
import json
import logging
import threading
from typing import Any, Optional

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from bms_backend.bms.monitoring_service import TelemetryFrame

logger = logging.getLogger(__name__)
router = APIRouter()


class TelemetryBroadcaster:
    """Fan-out queue manager distributing telemetry snapshots to WebSocket clients."""

    def __init__(self, *, max_queue_per_client: int = 16) -> None:
        self._max_queue = max_queue_per_client
        self._loop: Optional[asyncio.AbstractEventLoop] = None
        self._clients: set[asyncio.Queue[str]] = set()
        self._lock = threading.Lock()
        self._latest_json: Optional[str] = None

    def bind_loop(self, loop: asyncio.AbstractEventLoop) -> None:
        with self._lock:
            self._loop = loop

    def publish_frame(self, frame: TelemetryFrame) -> None:
        """Thread-safe hook registered on MonitoringService.subscribe()."""
        payload = json.dumps(frame.to_dict(), separators=(",", ":"))
        with self._lock:
            self._latest_json = payload
            loop = self._loop
            has_clients = bool(self._clients)
        if loop is not None and has_clients and not loop.is_closed():
            loop.call_soon_threadsafe(self._enqueue_all, payload)

    def _enqueue_all(self, payload: str) -> None:
        with self._lock:
            queues = list(self._clients)
        for q in queues:
            if q.full():
                try:
                    q.get_nowait()  # Drop oldest stale frame instead of stalling
                except asyncio.QueueEmpty:
                    pass
            try:
                q.put_nowait(payload)
            except asyncio.QueueFull:
                pass

    def register_client(self) -> tuple[asyncio.Queue[str], Optional[str]]:
        q: asyncio.Queue[str] = asyncio.Queue(maxsize=self._max_queue)
        with self._lock:
            self._clients.add(q)
            latest = self._latest_json
        return q, latest

    def unregister_client(self, q: asyncio.Queue[str]) -> None:
        with self._lock:
            self._clients.discard(q)


@router.websocket("/ws/telemetry")
async def telemetry_websocket(websocket: WebSocket) -> None:
    await websocket.accept()
    container: Any = websocket.app.state.bms
    broadcaster: TelemetryBroadcaster = container.broadcaster
    broadcaster.bind_loop(asyncio.get_running_loop())

    queue, latest = broadcaster.register_client()
    recv_task: Optional[asyncio.Task[dict[str, Any]]] = None
    try:
        if latest is not None:
            await websocket.send_text(latest)
        else:
            latest_frame = container.monitoring.get_latest()
            if latest_frame is not None:
                await websocket.send_text(
                    json.dumps(latest_frame.to_dict(), separators=(",", ":"))
                )

        recv_task = asyncio.create_task(websocket.receive())
        while True:
            send_wait = asyncio.create_task(queue.get())
            done, _ = await asyncio.wait(
                {recv_task, send_wait}, return_when=asyncio.FIRST_COMPLETED
            )
            if recv_task in done:
                send_wait.cancel()
                msg_in = recv_task.result()
                if msg_in.get("type") == "websocket.disconnect":
                    break
                recv_task = asyncio.create_task(websocket.receive())
            if send_wait in done:
                msg = send_wait.result()
                await websocket.send_text(msg)
    except WebSocketDisconnect:
        pass
    finally:
        if recv_task is not None and not recv_task.done():
            recv_task.cancel()
        broadcaster.unregister_client(queue)
