"""EmbeddingGemma 2 client (llama-server :8090): text, image and audio share one 768-d space.

Prefixes (SEARCH.md): documents `title: <t> | text: <x>`, queries `task: search result | query: <q>`.
Image/audio: GET /props -> media_marker, then POST /embeddings with multimodal_data (base64).
"""
from __future__ import annotations

import base64
import threading
from collections import OrderedDict

import httpx
import numpy as np

from . import config

_client = httpx.Client(base_url=config.EMBED_URL, timeout=120)
_marker: str | None = None
_qcache: "OrderedDict[str, np.ndarray]" = OrderedDict()
_qlock = threading.Lock()


def _norm(v: np.ndarray) -> np.ndarray:
    v = np.asarray(v, dtype=np.float32)
    if v.ndim > 1:  # some builds return per-token rows; pool them
        v = v.reshape(-1, v.shape[-1]).mean(0)
    n = float(np.linalg.norm(v))
    return (v / n).astype(np.float32) if n > 0 else v


def doc_text(title: str, text: str) -> str:
    return f"title: {title or 'none'} | text: {text}"


def query_text(q: str) -> str:
    return f"task: search result | query: {q}"


def texts(items: list[str]) -> list[np.ndarray]:
    if not items:
        return []
    out: list[np.ndarray] = []
    for i in range(0, len(items), 64):  # 64 per request: 4.6 ms each vs 14.8 ms one by one (MODELS_READY)
        batch = [s[:6000] for s in items[i:i + 64]]
        r = _client.post("/v1/embeddings", json={"input": batch})
        r.raise_for_status()
        data = sorted(r.json()["data"], key=lambda d: d["index"])
        out.extend(_norm(np.array(d["embedding"])) for d in data)
    return out


def query(q: str) -> np.ndarray:
    with _qlock:
        if q in _qcache:
            _qcache.move_to_end(q)
            return _qcache[q]
    v = texts([query_text(q)])[0]
    with _qlock:
        _qcache[q] = v
        if len(_qcache) > 256:
            _qcache.popitem(last=False)
    return v


def marker() -> str:
    global _marker
    if _marker is None:
        _marker = _client.get("/props").json()["media_marker"]
    return _marker


def media(data: bytes) -> np.ndarray:
    """Embed an image (JPEG/PNG bytes) or audio (16 kHz mono WAV bytes) through the mmproj."""
    b64 = base64.b64encode(data).decode()
    r = _client.post("/embeddings", json={"content": [
        {"prompt_string": "title: none | text: " + marker(), "multimodal_data": [b64]}]})
    r.raise_for_status()
    out = r.json()
    e = out[0]["embedding"] if isinstance(out, list) else out["data"][0]["embedding"]
    return _norm(np.array(e))


def healthy() -> bool:
    try:
        return _client.get("/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False
