"""FastAPI routes (ARCHITECTURE.md "Brain API routes"). Run: uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8765"""
from __future__ import annotations

import asyncio
import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, PlainTextResponse, Response, StreamingResponse

from . import config, embed, events, gateway, ingest, search, store, understand

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("papierkram.api")


@asynccontextmanager
async def lifespan(app: FastAPI):
    config.ensure_dirs()
    store.conn()
    loop = asyncio.get_running_loop()
    events.bind_loop(loop)
    tasks = [asyncio.create_task(ingest.worker(n)) for n in range(config.WORKERS)]
    for i in ingest.requeue_unfinished():
        ingest.enqueue(i)
    from . import proactive
    loop.run_in_executor(None, proactive.startup)  # links + cards for brains read in before memory.py / proactive.py
    log.info("brain at %s, %d vectors", config.BRAIN, store.VECS.count())
    yield
    for t in tasks:
        t.cancel()


app = FastAPI(title="Papierkram brain API", version="0.1.0", lifespan=lifespan)
# Teammates build against Saif's laptop through one ngrok tunnel (scripts/share.sh): any origin, no auth, demo data only.
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"],
                   expose_headers=["content-range", "accept-ranges", "content-length", "content-disposition"])
app.include_router(gateway.router)


def _row(item_id: str) -> dict:
    r = store.get_file(item_id)
    if not r:
        raise HTTPException(404, f"no item {item_id}")
    return r


@app.get("/health")
def health() -> dict:
    return {"ok": True, "queue": ingest.queue().qsize()}


@app.post("/ingest")
async def ingest_files(files: list[UploadFile] = File(...)) -> list[dict]:
    out = []
    for f in files:
        data = await f.read()
        res, bg = await asyncio.to_thread(ingest.ingest_bytes, f.filename or "upload", data, f.content_type)
        if bg:
            ingest.enqueue(res["id"])
        out.append(res)
    return out


@app.post("/items/{item_id}/reingest")
async def reingest(item_id: str) -> dict:
    _row(item_id)
    store.x("UPDATE files SET status='processing' WHERE id=?", (item_id,))
    ingest.enqueue(item_id)
    return {"id": item_id, "status": "processing"}


@app.get("/events")
async def sse() -> StreamingResponse:
    qu = events.subscribe()

    async def gen():
        try:
            yield "retry: 2000\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(qu.get(), timeout=15)
                    yield (msg if msg.startswith("event: ") else f"data: {msg}") + "\n\n"
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
        finally:
            events.unsubscribe(qu)

    return StreamingResponse(gen(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


@app.get("/search")
def do_search(q: str = "", kind: str | None = None, category: str | None = None,
              from_: str | None = Query(None, alias="from"), to: str | None = None, limit: int = 20,
              expand: int = 0) -> dict:
    return search.search(q, kind or None, category or None, from_ or None, to or None, max(1, min(limit, 100)))


@app.get("/items/{item_id}")
def item(item_id: str) -> dict:
    r = _row(item_id)
    v = store.verticals(r)
    segs = [dict(c) for c in store.q("SELECT chunk, start_s, end_s, page, text FROM chunks WHERE id=? ORDER BY chunk", (item_id,))]
    from . import memory
    related = [{"id": x["id"]} for x in memory.linked(item_id, 10)] or store.q(
        """SELECT DISTINCT f2.id FROM facets f1 JOIN facets f2 ON f1.norm=f2.norm AND f2.id<>f1.id
           WHERE f1.id=? AND f1.facet IN ('ref','orgs','people') AND length(f1.norm)>=4 LIMIT 10""", (item_id,))
    rel_cards = [search.card(dict(x)) for x in store.q(
        f"SELECT * FROM files WHERE id IN ({','.join('?' * len(related))})", tuple(x["id"] for x in related))] if related else []
    link = {x["id"]: x for x in memory.linked(item_id, 10)}
    for c in rel_cards:  # the reason and the line that proves it (memory.py), strongest first
        if c["id"] in link:
            c.update(why=[link[c["id"]]["why"]], passage=link[c["id"]]["passage"], weight=link[c["id"]]["weight"])
    rel_cards.sort(key=lambda c: -(c.get("weight") or 0))
    return {**search.card(r), "verticals": v, "full_text": r["full_text"] or "", "segments": segs,
            "related": rel_cards, "digest_path": r["digest_path"], "size": r["size"], "pages": r["pages"],
            "width": r["width"], "height": r["height"], "timings": json.loads(r["timings_json"] or "{}"),
            "error": r["error"]}


@app.get("/items/{item_id}/file")
def item_file(item_id: str):
    r = _row(item_id)
    p = ingest.abspath(r["path"])
    if not p.exists():
        raise HTTPException(404, "file missing")
    return FileResponse(p, media_type=r["mime"] or None, content_disposition_type="inline")


@app.get("/items/{item_id}/thumb")
def item_thumb(item_id: str):
    _row(item_id)
    for ext, mt in ((".jpg", "image/jpeg"), (".png", "image/png")):
        p = config.THUMBS / f"{item_id}{ext}"
        if p.exists():
            return FileResponse(p, media_type=mt, headers={"Cache-Control": "max-age=3600"})
    return Response(status_code=404)


@app.get("/items/{item_id}/digest")
def item_digest(item_id: str):
    r = _row(item_id)
    if not r["digest_path"]:
        raise HTTPException(404, "no digest yet")
    p = ingest.abspath(r["digest_path"])
    return PlainTextResponse(p.read_text(encoding="utf-8"), media_type="text/markdown; charset=utf-8")


@app.get("/browse")
def browse(path: str = "brain") -> dict:
    path = path.strip("/") or "brain"
    if not path.startswith("brain"):
        path = "brain/" + path
    parts = path.split("/")[1:]  # [category, year_month]
    rows = [dict(r) for r in store.q("SELECT * FROM files")]
    folders: dict[str, dict] = {}
    items = []
    for r in rows:
        segs = Path(r["path"]).parts[1:-1]  # brain/<cat>/<ym>/file
        if list(segs[: len(parts)]) != parts:
            continue
        if len(segs) > len(parts):
            sub = "/".join(["brain", *segs[: len(parts) + 1]])
            f = folders.setdefault(sub, {"path": sub, "name": segs[len(parts)], "count": 0, "from": None, "to": None})
            f["count"] += 1
            d = r["doc_date"]
            if d:
                f["from"] = min(f["from"] or d, d)
                f["to"] = max(f["to"] or d, d)
        else:
            items.append(search.card(r))
    crumbs = [{"name": p, "path": "/".join(path.split("/")[: i + 1])} for i, p in enumerate(path.split("/"))]
    items.sort(key=lambda c: c.get("doc_date") or "", reverse=True)
    return {"path": path, "breadcrumb": crumbs, "folders": sorted(folders.values(), key=lambda f: f["name"]), "items": items}


@app.get("/recent")
def recent(limit: int = 24) -> dict:
    """Newest files first (by ingest time), for the canvas home view."""
    rows = store.q("SELECT * FROM files ORDER BY created_at DESC, rowid DESC LIMIT ?", (max(1, min(limit, 200)),))
    return {"items": [search.card(dict(r)) for r in rows]}


@app.get("/context")
def context(ids: str = Query(..., description="comma-separated item ids, at most 5"), q: str = "") -> dict:
    """Facts + text (or the passages that matter for q) + linked files, so the chat can explain and connect files."""
    return understand.context([i.strip() for i in ids.split(",") if i.strip()], q)


@app.get("/deadlines")
def deadlines(from_: str | None = Query(None, alias="from"), to: str | None = None) -> dict:
    sql = "SELECT d.id, d.due, d.what, d.who, d.done FROM deadlines d WHERE 1=1"
    args: list = []
    if from_:
        sql += " AND d.due >= ?"
        args.append(from_)
    if to:
        sql += " AND d.due <= ?"
        args.append(to)
    out = []
    for d in store.q(sql + " ORDER BY d.due", args):
        r = store.get_file(d["id"])
        if not r:
            continue
        v = store.verticals(r)
        out.append({"date": d["due"], "label": d["what"], "who": d["who"], "id": d["id"], "urgency": v.get("urgency"),
                    "item": search.card(r)})
    return {"from": from_, "to": to, "events": out}


@app.get("/stats")
def stats() -> dict:
    by_cat = {r["category"]: r["n"] for r in store.q("SELECT category, count(*) n FROM files GROUP BY category")}
    by_kind = {r["kind"]: r["n"] for r in store.q("SELECT kind, count(*) n FROM files GROUP BY kind")}
    by_status = {r["status"]: r["n"] for r in store.q("SELECT status, count(*) n FROM files GROUP BY status")}
    vec = {r["modality"]: r["n"] for r in store.q("SELECT modality, count(*) n FROM vectors GROUP BY modality")}
    size = config.DB_PATH.stat().st_size if config.DB_PATH.exists() else 0
    return {"files": sum(by_cat.values()), "by_category": by_cat, "by_kind": by_kind, "by_status": by_status,
            "vectors": vec, "index_bytes": size, "queue": ingest.queue().qsize(), "embed_dim": config.EMBED_DIM,
            "models": {"chat": config.CHAT_URL, "extract": config.EXTRACT_URL, "embed": config.EMBED_URL},
            "embed_ok": embed.healthy()}


# Voice routes (plan/VOICE.md): WS /voice/live, POST /voice/save, GET /voice/health
from . import voice  # noqa: E402

app.include_router(voice.router)

# More UI routes (API_GUIDE.md §4b): list/filter, edit, trash, categories, facets, due-soon, .ics, ask, describe, export
from . import manage  # noqa: E402

app.include_router(manage.router)

# Desktop routes (BRAIN_HUB.md §5b, §6): point at files, watched folders (laptop only), screen context
from . import local, screen  # noqa: E402

app.include_router(local.router)
app.include_router(screen.router)

# v2 proactive cards (V2_PLAN.md, API_GUIDE.md §4d)
from . import drafts  # noqa: E402

app.include_router(drafts.router)
from . import skills  # noqa: E402
app.include_router(skills.router)
