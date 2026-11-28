"""Realtime event hub (WebSocket) + persisted event log + agent trace."""
from __future__ import annotations

import asyncio
import json
import time
from datetime import datetime

from fastapi import WebSocket

from . import db

_clients: set[WebSocket] = set()
_loop: asyncio.AbstractEventLoop | None = None


def set_loop(loop):
    global _loop
    _loop = loop


async def connect(ws: WebSocket):
    await ws.accept()
    _clients.add(ws)


def disconnect(ws: WebSocket):
    _clients.discard(ws)


async def _send_all(msg: str):
    dead = []
    for ws in list(_clients):
        try:
            await ws.send_text(msg)
        except Exception:
            dead.append(ws)
    for ws in dead:
        _clients.discard(ws)


def emit(type_: str, payload: dict, merchant_id: str | None = None, persist: bool = True):
    """Thread-safe broadcast from sync or async code."""
    msg = json.dumps({"type": type_, "payload": payload, "ts": datetime.now().isoformat(timespec="seconds")},
                     ensure_ascii=False, default=str)
    if persist:
        try:
            db.ex("INSERT INTO events(merchant_id,type,payload) VALUES(%s,%s,%s)", (merchant_id, type_, db.jdump(payload)))
        except Exception:
            pass
    if _loop is None:
        return
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is _loop:
        _loop.create_task(_send_all(msg))
    else:
        asyncio.run_coroutine_threadsafe(_send_all(msg), _loop)


def trace(step: str, detail: dict | None = None, via: str = "app", ms: int | None = None, merchant_id: str | None = None):
    emit("trace", {"step": step, "detail": detail or {}, "via": via, "ms": ms, "t": time.time()}, merchant_id)
