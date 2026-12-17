"""HTTP API for the Aktenlage screens. Every answer carries `_trace`: the MongoDB pipelines that produced it."""
from __future__ import annotations

import asyncio
import faulthandler
import json
import re
import signal
import shutil
import subprocess
import threading
import time
from pathlib import Path

from fastapi import Body, FastAPI, File, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles

from . import agent, ask, config, embed, graph, ingest, search, store

faulthandler.register(signal.SIGUSR1, all_threads=True)  # kill -USR1 <pid> dumps every thread's stack to the log
app = FastAPI(title="Aktenlage", docs_url="/api/docs", openapi_url="/api/openapi.json")
WEB = config.ROOT / "aktenlage-web"
NO_SENSITIVE = {"sensitive": 0, "full_text": 0}


class Ctx:
    def __init__(self, request: Request):
        self.org = request.headers.get("x-org") or request.query_params.get("org") or config.ORG
        self.user = request.headers.get("x-acting-as") or request.query_params.get("as") or config.DEFAULT_USER.get(self.org, "dr.hartmann")
        if config.USERS.get(self.user, {}).get("org") not in (self.org, None):
            self.user = config.DEFAULT_USER.get(self.org, "dr.hartmann")
        self.allowed = agent.allowed_for(self.user, self.org)
        self.t0 = time.perf_counter()
        self.trace = store.trace_start()

    def out(self, data: dict | list) -> JSONResponse:
        body = data if isinstance(data, dict) else {"items": data}
        body = {**store.to_json(body), "_trace": {"ms": round((time.perf_counter() - self.t0) * 1000, 1), "queries": self.trace,
                                                   "db": store.target_info(), "acting_as": self.user, "org": self.org}}
        return JSONResponse(body)

    def check(self, ws: str | None) -> None:
        if ws and ws not in self.allowed:
            store.log("access", "denied", self.user, ws, org=self.org)
            raise HTTPException(403, f"{config.USERS.get(self.user, {}).get('name', self.user)} is not on this file's team")


@app.on_event("startup")
def _startup() -> None:
    try:
        store.ensure_schema(search_indexes=False)
    except Exception:
        pass
    agent.start()


# ------------------------------------------------------------------ system and switching
@app.get("/api/health")
def health(request: Request):
    c = Ctx(request)
    return c.out({"db": store.server_info(), "embed": embed.healthy(), "chat": ask.chat_healthy(), "agent": agent.STATE,
                  "models": {"embed": {"url": config.EMBED_URL, "model": config.EMBED_MODEL},
                             "chat": {"url": config.CHAT_URL, "model": config.CHAT_MODEL}}})


@app.get("/api/target")
def get_target(request: Request):
    return Ctx(request).out(store.target_info())


@app.post("/api/target")
def set_target(request: Request, body: dict = Body(...)):
    try:
        info = store.use(body.get("target", ""))
    except ValueError as e:
        raise HTTPException(400, str(e))
    store.ensure_schema(search_indexes=False)
    c = Ctx(request)
    store.log("system", "target_switched", c.user, None, org=c.org, target=info["target"])
    return c.out({**info, "server": store.server_info()})


@app.get("/api/users")
def users(request: Request):
    c = Ctx(request)
    return c.out({"users": [{"id": k, **v} for k, v in config.USERS.items() if v["org"] == c.org], "orgs": config.ORGS})


# ------------------------------------------------------------------ today
@app.get("/api/today")
def today(request: Request):
    c = Ctx(request)
    due = store.agg("tasks", [
        {"$match": {"org": c.org, "workspace_id": {"$in": c.allowed}, "kind": "deadline", "status": "open"}},
        {"$set": {"days": {"$dateDiff": {"startDate": "$$NOW", "endDate": {"$dateFromString": {"dateString": "$due"}},
                                         "unit": "day", "timezone": "Europe/Berlin"}}}},
        {"$match": {"days": {"$gte": -1}}}, {"$sort": {"due": 1}}, {"$limit": 8},
        {"$lookup": {"from": "workspaces", "localField": "workspace_id", "foreignField": "_id", "as": "ws",
                     "pipeline": [{"$project": {"title": 1, "ref": 1, "type": 1}}]}},
        {"$set": {"ws": {"$first": "$ws"}}}], "due list: $dateDiff days left, $lookup matter")
    needs = store.agg("tasks", [
        {"$match": {"org": c.org, "workspace_id": {"$in": c.allowed}, "kind": {"$in": ["conflict", "contradiction"]}, "status": "open"}},
        {"$sort": {"created_at": -1}}, {"$limit": 6},
        {"$lookup": {"from": "workspaces", "localField": "workspace_id", "foreignField": "_id", "as": "ws",
                     "pipeline": [{"$project": {"title": 1, "ref": 1}}]}}, {"$set": {"ws": {"$first": "$ws"}}}],
        "needs you: conflicts and contradictions the agent found")
    filed = store.agg("documents", [
        {"$match": {"org": c.org, "workspace_id": {"$in": c.allowed}, "status": "ready"}},
        {"$sort": {"ready_at": -1}}, {"$limit": 8},
        {"$project": {"title": 1, "doc_label": 1, "doc_date": 1, "workspace_id": 1, "filed_by": 1, "filed_why": 1, "ready_at": 1, "name": 1}},
        {"$lookup": {"from": "workspaces", "localField": "workspace_id", "foreignField": "_id", "as": "ws",
                     "pipeline": [{"$project": {"title": 1, "ref": 1}}]}}, {"$set": {"ws": {"$first": "$ws"}}}],
        "just filed: newest understood documents")
    counts = store.agg("documents", [
        {"$match": {"org": c.org, "workspace_id": {"$in": c.allowed}}},
        {"$facet": {"status": [{"$group": {"_id": "$status", "n": {"$sum": 1}}}],
                    "totals": [{"$group": {"_id": None, "docs": {"$sum": 1}, "pages": {"$sum": "$pages"},
                                           "ocr": {"$sum": {"$cond": ["$ocr", 1, 0]}}, "bytes": {"$sum": "$size"}}}]}}],
        "counts: $facet over documents")
    return c.out({"due": due, "needs_you": needs, "filed": filed, "counts": counts[0] if counts else {}})


# ------------------------------------------------------------------ workspaces
@app.get("/api/workspaces")
def workspaces(request: Request, type: str | None = None):
    c = Ctx(request)
    m = {"org": c.org, "_id": {"$in": c.allowed}}
    if type:
        m["type"] = type
    rows = store.agg("workspaces", [
        {"$match": m},
        {"$lookup": {"from": "documents", "localField": "_id", "foreignField": "workspace_id", "as": "docs",
                     "pipeline": [{"$group": {"_id": None, "n": {"$sum": 1}, "last": {"$max": "$doc_date"}}}]}},
        {"$lookup": {"from": "tasks", "localField": "_id", "foreignField": "workspace_id", "as": "open",
                     "pipeline": [{"$match": {"status": "open"}}, {"$sort": {"due": 1}},
                                  {"$group": {"_id": None, "n": {"$sum": 1}, "next_due": {"$min": "$due"},
                                              "flags": {"$sum": {"$cond": [{"$in": ["$kind", ["conflict", "contradiction"]]}, 1, 0]}}}}]}},
        {"$project": {"title": 1, "ref": 1, "type": 1, "court": 1, "area": 1, "dob": 1, "insurer": 1, "team": 1, "parties": 1,
                      "docs": {"$ifNull": [{"$first": "$docs.n"}, 0]}, "last": {"$first": "$docs.last"},
                      "open": {"$ifNull": [{"$first": "$open.n"}, 0]}, "next_due": {"$first": "$open.next_due"},
                      "flags": {"$ifNull": [{"$first": "$open.flags"}, 0]}}},
        {"$sort": {"next_due": 1, "ref": 1}}], "workspaces: $lookup document counts and open tasks")
    rows.sort(key=lambda r: (r.get("next_due") is None, r.get("next_due") or "", r.get("ref", "")))
    return c.out({"items": rows})


@app.get("/api/workspaces/{ws_id}")
def workspace(request: Request, ws_id: str):
    c = Ctx(request)
    c.check(ws_id)
    w = store.find("workspaces", {"_id": ws_id}, "the matter or patient")
    if not w:
        raise HTTPException(404)
    docs = store.find("documents", {"workspace_id": ws_id}, "documents of the file",
                      {"title": 1, "doc_type": 1, "doc_label": 1, "doc_date": 1, "sender": 1, "pages": 1, "status": 1, "kind": 1,
                       "name": 1, "ocr": 1, "summary": 1, "masked": 1, "deadlines": 1, "people": 1},
                      sort=[("doc_date", -1)])
    tasks = store.find("tasks", {"workspace_id": ws_id}, "tasks of the file", sort=[("status", -1), ("due", 1)])
    people = store.agg("edges", [
        {"$match": {"workspace_id": ws_id, "kind": "mentions"}},
        {"$group": {"_id": "$entity", "docs": {"$addToSet": "$doc"}, "roles": {"$addToSet": "$why"}}},
        {"$set": {"n": {"$size": "$docs"}}}, {"$sort": {"n": -1}}, {"$limit": 14},
        {"$lookup": {"from": "entities", "localField": "_id", "foreignField": "_id", "as": "e"}},
        {"$project": {"n": 1, "roles": 1, "name": {"$first": "$e.name"}, "type": {"$first": "$e.type"}}}],
        "people and organisations: $group edges by entity")
    store.log("access", "opened_file", c.user, ws_id, org=c.org)
    return c.out({"workspace": w[0], "documents": docs, "tasks": tasks, "people": people})


# ------------------------------------------------------------------ documents
@app.get("/api/documents")
def register(request: Request, doc_type: str | None = None, workspace_id: str | None = None, year: str | None = None,
             sort: str = "doc_date", order: int = -1, skip: int = 0, limit: int = 50):
    c = Ctx(request)
    m: dict = {"org": c.org, "workspace_id": {"$in": c.allowed}}
    if workspace_id:
        c.check(workspace_id)
        m["workspace_id"] = workspace_id
    if doc_type:
        m["doc_type"] = doc_type
    if year:
        m["doc_date"] = {"$regex": f"^{re.escape(year)}"}
    sort_field = sort if sort in ("doc_date", "title", "sender", "doc_type") else "doc_date"
    base = {"org": c.org, "workspace_id": m["workspace_id"]}
    res = store.agg("documents", [
        {"$match": base},
        {"$facet": {
            "rows": [{"$match": m}, {"$sort": {sort_field: order, "_id": 1}}, {"$skip": skip}, {"$limit": limit},
                     {"$project": {"title": 1, "doc_type": 1, "doc_label": 1, "doc_date": 1, "sender": 1, "pages": 1,
                                   "workspace_id": 1, "status": 1, "deadlines": 1, "kind": 1, "ocr": 1}}],
            "total": [{"$match": m}, {"$count": "n"}],
            "doc_type": [{"$group": {"_id": "$doc_type", "label": {"$first": "$doc_label"}, "n": {"$sum": 1}}}, {"$sort": {"n": -1}}],
            "workspace": [{"$group": {"_id": "$workspace_id", "n": {"$sum": 1}}}, {"$sort": {"n": -1}}],
            "year": [{"$group": {"_id": {"$substrCP": [{"$ifNull": ["$doc_date", "0000"]}, 0, 4]}, "n": {"$sum": 1}}}, {"$sort": {"_id": -1}}],
        }}], "register: one $facet for rows, totals and filter counts", collation={"locale": "de", "strength": 1})
    r = res[0]
    titles = {w["_id"]: f"{w.get('ref', '')} · {w['title']}" for w in store.db().workspaces.find({"org": c.org}, {"title": 1, "ref": 1})}
    for row in r["workspace"]:
        row["label"] = titles.get(row["_id"], "Posteingang")
    for row in r["rows"]:
        row["ws_label"] = titles.get(row["workspace_id"], "Posteingang")
    return c.out({"rows": r["rows"], "total": (r["total"] or [{"n": 0}])[0]["n"],
                  "facets": {"doc_type": r["doc_type"], "workspace": r["workspace"], "year": r["year"]}})


def _decrypt_sensitive(raw: dict) -> dict:
    out = {}
    for k, v in (raw.get("sensitive") or {}).items():
        try:
            out[k] = store.ce().decrypt(v)
        except Exception:
            out[k] = None  # key destroyed: unreadable for good
    return out


@app.get("/api/documents/{doc_id}")
def document(request: Request, doc_id: str, reveal: bool = False):
    c = Ctx(request)
    raw = store.raw_db().documents.find_one({"_id": doc_id})
    store.trace_add("documents", "the document (encrypted fields stay sealed until asked)", {"filter": {"_id": doc_id}}, 0, 1 if raw else 0, "find")
    if not raw:
        raise HTTPException(404)
    c.check(raw.get("workspace_id"))
    clear = _decrypt_sensitive(raw)
    key_alive = all(v is not None for v in clear.values())
    doc = {k: v for k, v in raw.items() if k != "sensitive"}
    doc["sensitive"] = {k: {"masked": raw.get("masked", {}).get(k), "stored_as": f"Binary(6) · {len(v)} bytes",
                            **({"value": clear[k]} if reveal and clear.get(k) else {})}
                        for k, v in (raw.get("sensitive") or {}).items()}
    doc["key_alive"] = key_alive
    flags = store.find("tasks", {"$or": [{"proof.doc_id": doc_id}, {"proof.other_id": doc_id}], "kind": {"$in": ["contradiction", "deadline", "conflict"]}},
                       "what the agent found in this document")
    access = store.agg("audit", [{"$match": {"doc_id": doc_id}}, {"$sort": {"ts": -1}}, {"$limit": 12},
                                 {"$project": {"_id": 0, "ts": 1, "action": 1, "actor": "$meta.actor"}}], "access log (time series)")
    ws = store.db().workspaces.find_one({"_id": raw.get("workspace_id")}, {"title": 1, "ref": 1, "type": 1})
    sim = search.similar(doc_id, c.org, c.allowed)
    store.log("access", "revealed" if reveal else "read", c.user, raw.get("workspace_id"), org=c.org, doc_id=doc_id)
    return c.out({"document": doc, "workspace": ws, "flags": flags, "access": access, "similar": sim})


@app.get("/api/documents/{doc_id}/raw")
def document_raw(request: Request, doc_id: str):
    """The record as anyone with database access sees it, without the firm's key."""
    c = Ctx(request)
    raw = store.raw_db().documents.find_one({"_id": doc_id}, {"full_text": 0, "pages_text": 0})
    if not raw:
        raise HTTPException(404)
    c.check(raw.get("workspace_id"))
    raw["full_text"] = "…"
    return c.out({"record": raw})


def _original(doc_id: str) -> tuple[dict, bytes]:
    d = store.db().documents.find_one({"_id": doc_id}, {"file_id": 1, "name": 1, "mime": 1, "workspace_id": 1, "kind": 1})
    if not d:
        raise HTTPException(404)
    return d, store.fs().open_download_stream(d["file_id"]).read()


@app.get("/api/documents/{doc_id}/file")
def document_file(request: Request, doc_id: str):
    c = Ctx(request)
    d, data = _original(doc_id)
    c.check(d.get("workspace_id"))
    store.log("access", "downloaded", c.user, d.get("workspace_id"), org=c.org, doc_id=doc_id)
    return Response(data, media_type=d["mime"], headers={"Content-Disposition": f'inline; filename="{d["name"]}"'})


@app.get("/api/documents/{doc_id}/page/{n}.png")
def document_page(request: Request, doc_id: str, n: int):
    c = Ctx(request)
    cache = config.WORK / "pages" / f"{doc_id}-{n}.png"
    d, data = _original(doc_id)
    c.check(d.get("workspace_id"))
    if d["kind"] == "image":
        return Response(data, media_type=d["mime"])
    if not cache.exists():
        cache.parent.mkdir(parents=True, exist_ok=True)
        src = config.WORK / "pages" / f"{doc_id}.pdf"
        src.write_bytes(data)
        subprocess.run(["pdftoppm", "-f", str(n), "-l", str(n), "-r", "110", "-png", "-singlefile", str(src), str(cache)[:-4]],
                       capture_output=True, timeout=60)
        src.unlink(missing_ok=True)
    if not cache.exists():
        raise HTTPException(404)
    return FileResponse(cache, media_type="image/png")


# ------------------------------------------------------------------ search, ask, graph
@app.get("/api/search")
def do_search(request: Request, q: str, workspace_id: str | None = None, limit: int = 10):
    c = Ctx(request)
    if workspace_id:
        c.check(workspace_id)
    rows = search.hybrid(q, c.org, c.allowed, workspace_id, limit)
    titles = {w["_id"]: w for w in store.db().workspaces.find({"org": c.org}, {"title": 1, "ref": 1})}
    for r in rows:
        w = titles.get(r["workspace_id"])
        r["ws_label"] = f"{w.get('ref', '')} · {w['title']}" if w else "Posteingang"
    store.log("search", "searched", c.user, workspace_id, org=c.org, n=len(rows))
    return c.out({"q": q, "results": rows})


@app.post("/api/ask")
def do_ask(request: Request, body: dict = Body(...)):
    c = Ctx(request)
    ws = body.get("workspace_id")
    if ws:
        c.check(ws)
    return c.out(ask.ask(body["q"], c.org, c.allowed, ws, use_model=body.get("model", True)))


@app.get("/api/graph/{ws_id}")
def get_graph(request: Request, ws_id: str):
    c = Ctx(request)
    c.check(ws_id)
    return c.out(graph.graph_for(ws_id, c.allowed))


@app.get("/api/conflict")
def conflict(request: Request, name: str):
    c = Ctx(request)
    res = graph.conflict_check(name, c.org)
    store.log("conflict", "checked", c.user, None, org=c.org, n=len(res["matches"]))
    return c.out(res)


# ------------------------------------------------------------------ ingest
@app.post("/api/batches")
def new_batch(request: Request, body: dict = Body(...)):
    c = Ctx(request)
    paths = body.get("paths") or [str(config.CORPUS / c.org)]
    return c.out(ingest.start_batch(paths, body.get("label", ""), c.user, int(body.get("limit", 500))))


@app.get("/api/batches")
def batches(request: Request):
    c = Ctx(request)
    rows = store.find("batches", {"org": c.org}, "batches", sort=[("started_at", -1)], limit=5)
    for b in rows[:1]:
        b["throughput"] = store.agg("audit", [
            {"$match": {"batch_id": b["_id"], "action": "indexed"}},
            {"$group": {"_id": {"$dateTrunc": {"date": "$ts", "unit": "second", "binSize": 5}}, "n": {"$sum": 1}}},
            {"$sort": {"_id": 1}},
            {"$setWindowFields": {"sortBy": {"_id": 1}, "output": {
                "per_min": {"$avg": {"$multiply": ["$n", 12]}, "window": {"documents": [-3, 0]}},
                "done": {"$sum": "$n", "window": {"documents": ["unbounded", "current"]}}}}}],
            "throughput: $dateTrunc buckets + $setWindowFields moving average")
    return c.out({"items": rows})


@app.post("/api/upload")
async def upload(request: Request, file: UploadFile = File(...), workspace_id: str | None = None):
    c = Ctx(request)
    if workspace_id:
        c.check(workspace_id)
    dest = config.WORK / "uploads" / Path(file.filename or "datei").name
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)
    # OCR and embedding take seconds: keep them off the event loop so live updates and other requests go on
    res = await asyncio.to_thread(ingest.ingest_now, dest, c.user, workspace_id)
    return c.out(res)


@app.post("/api/tasks/{task_id}/done")
def task_done(request: Request, task_id: str):
    from bson import ObjectId
    c = Ctx(request)
    store.db().tasks.update_one({"_id": ObjectId(task_id)}, {"$set": {"status": "done", "done_by": c.user, "done_at": store.now()}})
    store.log("task", "done", c.user, None, org=c.org)
    return c.out({"ok": True})


# ------------------------------------------------------------------ live feed (change streams)
class Hub:
    """One change stream for the whole server, fanned out to every open browser.

    The stream runs in one daemon thread; each /api/events connection only awaits its own
    asyncio queue, so open tabs hold no worker thread and closed tabs are dropped at once.
    The thread reopens the stream when the database target is switched."""

    PIPE = [{"$match": {"ns.coll": {"$in": ["documents", "tasks", "batches"]}, "operationType": {"$in": ["insert", "update"]}}},
            {"$project": {"ns.coll": 1, "operationType": 1, "documentKey": 1, "updateDescription.updatedFields.status": 1,
                          "fullDocument.title": 1, "fullDocument.kind": 1, "fullDocument.org": 1, "fullDocument.name": 1}}]

    def __init__(self):
        self.subs: set[tuple[asyncio.Queue, asyncio.AbstractEventLoop]] = set()
        self.lock = threading.Lock()
        self.thread: threading.Thread | None = None

    def subscribe(self) -> asyncio.Queue:
        q: asyncio.Queue = asyncio.Queue(maxsize=200)
        with self.lock:
            self.subs.add((q, asyncio.get_running_loop()))
            if not self.thread or not self.thread.is_alive():
                self.thread = threading.Thread(target=self._run, name="events-hub", daemon=True)
                self.thread.start()
        return q

    def unsubscribe(self, q: asyncio.Queue):
        with self.lock:
            self.subs = {s for s in self.subs if s[0] is not q}

    def _publish(self, ev: dict):
        with self.lock:
            subs = list(self.subs)
        for q, loop in subs:
            loop.call_soon_threadsafe(lambda q=q: q.full() or q.put_nowait(ev))

    def _run(self):
        while True:
            target = config.TARGET
            try:
                with store.db().watch(self.PIPE, max_await_time_ms=1000) as stream:
                    while config.TARGET == target:
                        ch = stream.try_next()
                        if ch is None:
                            continue
                        fd = ch.get("fullDocument") or {}
                        self._publish({"org": fd.get("org"), "coll": ch["ns"]["coll"], "op": ch["operationType"],
                                       "id": str(ch["documentKey"]["_id"]),
                                       "status": (ch.get("updateDescription") or {}).get("updatedFields", {}).get("status"),
                                       "title": fd.get("title") or fd.get("name"), "kind": fd.get("kind")})
            except Exception as e:  # network blip or target switch mid-call: wait, then reopen
                print("events hub:", type(e).__name__, str(e)[:120], flush=True)
                time.sleep(2)


hub = Hub()


@app.get("/api/events")
async def events(request: Request):
    org = request.headers.get("x-org") or request.query_params.get("org") or config.ORG
    q = hub.subscribe()

    async def gen():
        try:
            yield "retry: 2000\n\n"
            while True:
                try:
                    ev = await asyncio.wait_for(q.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                if ev.pop("org", None) not in (None, org):
                    continue
                yield f"data: {json.dumps(ev, default=str)}\n\n"
        finally:
            hub.unsubscribe(q)

    return StreamingResponse(gen(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})


# ------------------------------------------------------------------ system / privacy proof
@app.get("/api/system")
def system(request: Request):
    c = Ctx(request)
    d = store.db()
    colls = []
    for name in ["documents", "chunks", "entities", "edges", "tasks", "workspaces", "batches", "audit", "originals.files", "originals.chunks"]:
        try:
            idx = [i["name"] for i in d[name].list_indexes()] if not name.startswith("audit") else ["meta.workspace_id_1_ts_-1"]
        except Exception:
            idx = []
        colls.append({"name": name, "count": d[name].estimated_document_count(), "indexes": idx})
    keys = []
    for k in store.plain()["encryption"]["__keyVault"].find({}, {"keyAltNames": 1, "creationDate": 1}):
        alt = (k.get("keyAltNames") or [""])[0]
        if alt.startswith("ws:"):
            keys.append({"workspace_id": alt[3:], "created": k.get("creationDate")})
    titles = {w["_id"]: f"{w.get('ref', '')} · {w['title']}" for w in d.workspaces.find({"org": c.org}, {"title": 1, "ref": 1})}
    keys = [{**k, "label": titles.get(k["workspace_id"], k["workspace_id"])} for k in keys if k["workspace_id"] in titles or k["workspace_id"].startswith("inbox_")]
    log = store.agg("audit", [{"$match": {"meta.org": c.org}}, {"$sort": {"ts": -1}}, {"$limit": 25},
                              {"$project": {"_id": 0, "ts": 1, "action": 1, "actor": "$meta.actor", "kind": "$meta.kind",
                                            "workspace_id": "$meta.workspace_id", "doc_id": 1}}], "access log: audit time series")
    loop = lambda u: any(h in u for h in ("127.0.0.1", "localhost", "::1"))
    return c.out({"server": store.server_info(), "collections": colls, "search_indexes": store.search_index_status(),
                  "keys": keys, "log": log,
                  "models": [{"name": "Embeddings", "model": config.EMBED_MODEL, "url": config.EMBED_URL, "local": loop(config.EMBED_URL),
                              "up": embed.healthy()},
                             {"name": "Chat", "model": config.CHAT_MODEL, "url": config.CHAT_URL, "local": loop(config.CHAT_URL),
                              "up": ask.chat_healthy()},
                             {"name": "OCR", "model": "Tesseract deu+eng", "url": "in process", "local": True, "up": True}],
                  "agent": agent.STATE})


@app.post("/api/workspaces/{ws_id}/destroy-key")
def destroy_key(request: Request, ws_id: str, body: dict = Body(...)):
    c = Ctx(request)
    c.check(ws_id)
    if body.get("confirm") != ws_id:
        raise HTTPException(400, "confirm with the workspace id")
    ok = store.shred(ws_id)
    store.log("system", "key_destroyed", c.user, ws_id, org=c.org)
    return c.out({"destroyed": ok, "workspace_id": ws_id})


if WEB.exists():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
