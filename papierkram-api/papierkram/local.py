"""Point at files on this laptop instead of uploading them (BRAIN_HUB.md §5b).

    POST   /ingest/path   {paths: [...], recursive: true}   copy files (or whole folders) from disk into the brain
    POST   /watch         {path, recursive, existing}       ingest every new file that appears in a folder
    GET    /watch                                           the watched folders
    DELETE /watch/{id}                                      stop watching

These routes read the laptop's disk, so they answer only to requests made ON the laptop: anything that came through the
ngrok tunnel (it adds X-Forwarded-* headers and a public Host) gets 403. And only paths under the allowed roots are read:
env PAPIERKRAM_ALLOWED_ROOTS (separated by ":"), default the repo's demo-data folders (test data only).
The original file is never changed or moved: the brain keeps its own copy.
"""
from __future__ import annotations

import ipaddress
import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from . import config, events, ingest, store

log = logging.getLogger("papierkram.local")
router = APIRouter(tags=["local files"])

_default_roots = [config.ROOT / d for d in ("demo-data", "demo-data-plus", "demo-data-expat")]
ROOTS = [Path(p).expanduser().resolve() for p in
         (os.environ.get("PAPIERKRAM_ALLOWED_ROOTS", "").split(os.pathsep) if os.environ.get("PAPIERKRAM_ALLOWED_ROOTS")
          else _default_roots) if p]
MAX_FILES = 500
MAX_BYTES = 200 * 1024 * 1024
PROXY_HEADERS = ("x-forwarded-for", "x-forwarded-host", "x-forwarded-proto", "x-real-ip", "forwarded")


def require_local(request: Request) -> None:
    """403 unless the request was made on this machine and did not pass through a proxy or tunnel."""
    client = request.client.host if request.client else ""
    try:
        loop_client = ipaddress.ip_address(client).is_loopback
    except ValueError:
        loop_client = client == "testclient"
    host = (request.headers.get("host") or "").rsplit(":", 1)[0].strip("[]").lower()
    proxied = any(h in request.headers for h in PROXY_HEADERS) or any(k.startswith("ngrok-") for k in request.headers)
    if not loop_client or proxied or host not in ("127.0.0.1", "localhost", "::1", "testserver"):
        raise HTTPException(403, "this route reads the laptop's disk: only callable on the laptop itself, not through the tunnel")


def _allowed(p: Path) -> Path:
    rp = p.expanduser().resolve()
    if not any(rp == r or r in rp.parents for r in ROOTS):
        raise HTTPException(403, f"{p} is outside the allowed folders ({', '.join(str(r) for r in ROOTS)}); "
                                 "set PAPIERKRAM_ALLOWED_ROOTS to add one")
    return rp


PARTIAL = (".crdownload", ".part", ".partial", ".download", ".tmp")  # downloads and copies still being written


def _inside_roots(p: Path) -> bool:
    rp = p.resolve()
    return any(rp == r or r in rp.parents for r in ROOTS)


def _files(root: Path, recursive: bool) -> list[Path]:
    if root.is_file():
        return [root]
    it = root.rglob("*") if recursive else root.glob("*")
    out = []
    for f in it:
        rel_parts = f.relative_to(root).parts
        if any(part.startswith((".", "~$")) for part in rel_parts) or not f.is_file() or f.name.endswith(".digest.md"):
            continue
        if f.name.lower().endswith(PARTIAL):
            continue
        if not _inside_roots(f):  # a symlink inside an allowed folder must not lead outside it (Fable review 4.3 #3)
            log.warning("skipped %s: it links outside the allowed folders", f)
            continue
        out.append(f)
    return sorted(out)


def _ingest_file(f: Path) -> dict:
    size = f.stat().st_size
    if size > MAX_BYTES:
        return {"path": str(f), "skipped": f"larger than {MAX_BYTES // 2**20} MB"}
    res, bg = ingest.ingest_bytes(f.name, f.read_bytes(), None, f.stat().st_mtime)
    if bg:
        ingest.enqueue(res["id"], events._loop)  # safe from any thread
    return {"path": str(f), **res}


class PathsIn(BaseModel):
    paths: list[str] = Field(..., min_length=1)
    recursive: bool = True


@router.post("/ingest/path")
def ingest_path(body: PathsIn, request: Request) -> dict:
    """Same pipeline and /events as a drop; the answer lists each file's id (or why it was skipped)."""
    require_local(request)
    files: list[Path] = []
    missing = []
    for p in body.paths:
        rp = _allowed(Path(p))
        if not rp.exists():
            missing.append(p)
            continue
        files += _files(rp, body.recursive)
    if len(files) > MAX_FILES:
        raise HTTPException(413, f"{len(files)} files; at most {MAX_FILES} per call")
    out = [_ingest_file(f) for f in files]
    return {"accepted": [o for o in out if "skipped" not in o], "skipped": [o for o in out if "skipped" in o],
            "missing": missing}


# ---------------------------------------------------------------- watched folders
class WatchIn(BaseModel):
    path: str
    recursive: bool = True
    existing: bool = True  # also ingest the files already there (duplicates are skipped by content)


_watches: dict[str, dict] = {}
_seen: dict[str, dict[str, tuple[int, float]]] = {}   # watch id -> {file: (size, mtime)} already handled
_pending: dict[str, dict[str, tuple[int, float]]] = {}  # seen once; ingested when unchanged at the next scan
_wlock = threading.Lock()
_thread: threading.Thread | None = None
POLL_S = 3.0


def _save() -> None:
    store.x("INSERT OR REPLACE INTO meta VALUES ('watches', ?)", (json.dumps(list(_watches.values())),))


def _load() -> None:
    r = store.q1("SELECT value FROM meta WHERE key='watches'")
    for w in json.loads(r["value"]) if r else []:
        if Path(w["path"]).exists():
            _watches[w["id"]] = w
            _seen[w["id"]] = {}
            _pending[w["id"]] = {}


def _scan(w: dict) -> None:
    root = Path(w["path"])
    if not root.exists():
        return
    seen, pend = _seen[w["id"]], _pending[w["id"]]
    for f in _files(root, w["recursive"]):
        try:
            st = f.stat()
        except OSError:
            continue
        sig, key = (st.st_size, st.st_mtime), str(f)
        if seen.get(key) == sig:
            continue
        if pend.get(key) == sig:  # unchanged since the last scan: the writer (scanner, download) is done
            try:
                r = _ingest_file(f)
                w["ingested"] = w.get("ingested", 0) + (0 if r.get("duplicate") or "skipped" in r else 1)
                w["last"] = {"file": f.name, "id": r.get("id"), "at": store.now_iso()}
            except Exception as e:  # one bad file must not stop the watch
                log.warning("watch %s: %s failed: %s", w["id"], f, e)
            seen[key] = sig
            pend.pop(key, None)
        else:
            pend[key] = sig


def _loop() -> None:
    while events._loop is None:  # wait for the API to start (the ingest queue lives on its loop)
        time.sleep(0.5)
    with _wlock:
        _load()
    while True:
        with _wlock:
            ws = list(_watches.values())
        for w in ws:
            try:
                _scan(w)
            except Exception as e:
                log.warning("watch %s failed: %s", w.get("id"), e)
        time.sleep(POLL_S)


def _ensure_thread() -> None:
    global _thread
    if _thread is None or not _thread.is_alive():
        _thread = threading.Thread(target=_loop, name="papierkram-watch", daemon=True)
        _thread.start()


@router.post("/watch")
def add_watch(body: WatchIn, request: Request) -> dict:
    require_local(request)
    rp = _allowed(Path(body.path))
    if not rp.is_dir():
        raise HTTPException(422, f"{rp} is not a folder")
    with _wlock:
        for w in _watches.values():
            if w["path"] == str(rp):
                return {"watch": w, "already": True}
        w = {"id": "w_" + uuid.uuid4().hex[:6], "path": str(rp), "recursive": body.recursive, "since": store.now_iso(),
             "ingested": 0}
        _watches[w["id"]] = w
        _seen[w["id"]] = {}
        _pending[w["id"]] = {}
        if not body.existing:  # only files that appear from now on
            _seen[w["id"]] = {str(f): (f.stat().st_size, f.stat().st_mtime) for f in _files(rp, body.recursive)}
        _save()
    _ensure_thread()
    return {"watch": w, "poll_s": POLL_S}


@router.get("/watch")
def list_watches(request: Request) -> dict:
    require_local(request)
    with _wlock:
        return {"watches": list(_watches.values()), "allowed_roots": [str(r) for r in ROOTS], "poll_s": POLL_S}


@router.delete("/watch/{watch_id}")
def stop_watch(watch_id: str, request: Request) -> dict:
    require_local(request)
    with _wlock:
        w = _watches.pop(watch_id, None)
        _seen.pop(watch_id, None)
        _pending.pop(watch_id, None)
        _save()
    if not w:
        raise HTTPException(404, f"no watch {watch_id}")
    return {"stopped": w}


_ensure_thread()  # resumes saved watches once the API is up
