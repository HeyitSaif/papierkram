"""EmbeddingGemma client (llama-server on 127.0.0.1:8090, 768-d). Runs on this machine; text never leaves it.

Prefixes as the model card asks: documents `title: <t> | text: <x>`, queries `task: search result | query: <q>`."""
from __future__ import annotations

import threading
from collections import OrderedDict

import httpx
import numpy as np

from . import config

_client = httpx.Client(base_url=config.EMBED_URL, timeout=120)
_qcache: "OrderedDict[str, list[float]]" = OrderedDict()
_qlock = threading.Lock()


def _norm(v) -> list[float]:
    a = np.asarray(v, dtype=np.float32)
    if a.ndim > 1:
        a = a.reshape(-1, a.shape[-1]).mean(0)
    n = float(np.linalg.norm(a))
    return (a / n if n > 0 else a).astype(float).tolist()


def doc_text(title: str, text: str) -> str:
    return f"title: {title or 'none'} | text: {text}"


def texts(items: list[str]) -> list[list[float]]:
    out: list[list[float]] = []
    for i in range(0, len(items), 32):
        batch = [s[:1800] for s in items[i:i + 32]]
        r = _client.post("/v1/embeddings", json={"input": batch})
        r.raise_for_status()
        data = sorted(r.json()["data"], key=lambda d: d["index"])
        out.extend(_norm(d["embedding"]) for d in data)
    return out


def query(q: str) -> list[float]:
    with _qlock:
        if q in _qcache:
            _qcache.move_to_end(q)
            return _qcache[q]
    v = texts([f"task: search result | query: {q}"])[0]
    with _qlock:
        _qcache[q] = v
        if len(_qcache) > 256:
            _qcache.popitem(last=False)
    return v


def healthy() -> bool:
    try:
        return _client.get("/health", timeout=2).status_code == 200
    except httpx.HTTPError:
        return False
