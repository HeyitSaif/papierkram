"""Tiny in-process pub/sub for GET /events (SSE). Thread-safe publish from worker threads."""
from __future__ import annotations

import asyncio
import json

_subs: set[asyncio.Queue] = set()
_loop: asyncio.AbstractEventLoop | None = None


def bind_loop(loop: asyncio.AbstractEventLoop) -> None:
    global _loop
    _loop = loop


def subscribe() -> asyncio.Queue:
    qu: asyncio.Queue = asyncio.Queue(maxsize=500)
    _subs.add(qu)
    return qu


def unsubscribe(qu: asyncio.Queue) -> None:
    _subs.discard(qu)


def _put(msg: str) -> None:
    for qu in list(_subs):
        try:
            qu.put_nowait(msg)
        except asyncio.QueueFull:
            pass


def publish(event: dict, name: str | None = None) -> None:
    """name=None: an unnamed `data:` line (ingest progress, read with es.onmessage).
    name="draft": `event: draft` (read with es.addEventListener("draft", ...)), so old listeners ignore it."""
    msg = json.dumps(event, ensure_ascii=False)
    if name:
        msg = f"event: {name}\ndata: {msg}"
    if _loop is None:
        return
    try:
        running = asyncio.get_running_loop()
    except RuntimeError:
        running = None
    if running is _loop:
        _put(msg)
    else:
        _loop.call_soon_threadsafe(_put, msg)
