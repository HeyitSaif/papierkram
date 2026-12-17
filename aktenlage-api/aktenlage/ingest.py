"""Ingest: original into GridFS, text out (OCR when needed), facts by rules, chunks with vectors, one transaction.

Stages a document passes, visible on the batch screen:
  received  the original is stored in GridFS
  indexed   text and vectors are in `chunks`: findable by words and meaning (searchable)
  ready     the agent has filed it, linked it in the graph and written its cards (understood)
"""
from __future__ import annotations

import hashlib
import json
import queue
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from pymongo.errors import DuplicateKeyError

from . import config, embed, extract, facts, store

SKIP = {"workspace.json", "org.json", "MANIFEST.csv", "QA.json", ".DS_Store"}
_pool = ThreadPoolExecutor(max_workers=config.WORKERS)
_urgent = ThreadPoolExecutor(max_workers=1)   # a single dropped file never waits behind a batch


def new_id(prefix: str = "f") -> str:
    return f"{prefix}_{uuid.uuid4().hex[:8]}"


def org_of(path: Path) -> str:
    for part in path.resolve().parts:
        if part in config.ORGS:
            return part
    return config.ORG


def workspace_of(path: Path) -> str | None:
    """A file inside a matter or patient folder belongs to it (the folder is the paper file)."""
    for parent in path.resolve().parents:
        w = parent / "workspace.json"
        if w.exists():
            return json.loads(w.read_text())["_id"]
    return None


def chunk_pages(pages: list[str], size: int = config.CHUNK_CHARS) -> list[dict]:
    out = []
    for pno, text in enumerate(pages, 1):
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        buf = ""
        for para in paras:
            if len(buf) + len(para) > size and buf:
                out.append({"page": pno, "text": buf.strip()})
                buf = ""
            while len(para) > size:
                out.append({"page": pno, "text": para[:size]})
                para = para[size - 150:]
            buf += para + "\n\n"
        if buf.strip():
            out.append({"page": pno, "text": buf.strip()})
    return out


def ingest_file(path: Path, *, org: str | None = None, workspace_id: str | None = None, batch_id: str | None = None,
                actor: str = "system") -> dict:
    t0 = time.perf_counter()
    org = org or org_of(path)
    workspace_id = workspace_id or workspace_of(path)
    inbox = workspace_id is None
    workspace_id = workspace_id or f"inbox_{org}"
    data = path.read_bytes()
    sha = hashlib.sha256(data).hexdigest()
    d = store.db()
    have = d.documents.find_one({"org": org, "sha256": sha}, {"_id": 1, "status": 1})
    if have:
        _count(batch_id, "duplicate")
        return {"id": have["_id"], "duplicate": True}
    doc_id = new_id()
    file_id = store.fs().upload_from_stream(path.name, data, metadata={"org": org, "doc_id": doc_id, "sha256": sha})
    kind = extract.kind_of(path.name)
    try:
        d.documents.insert_one({"_id": doc_id, "org": org, "name": path.name, "ext": path.suffix.lower(), "kind": kind,
                                "mime": extract.mime_of(path.name), "size": len(data), "sha256": sha, "file_id": file_id,
                                "workspace_id": workspace_id, "inbox": inbox, "batch_id": batch_id,
                                "status": "received", "created_at": store.now_iso(), "updated_at": store.now_iso()})
    except DuplicateKeyError:
        store.fs().delete(file_id)
        return {"id": None, "duplicate": True}
    _count(batch_id, "received", len(data))
    store.log("ingest", "received", actor, workspace_id, org=org, doc_id=doc_id, batch_id=batch_id)

    ex = extract.extract(path)
    full = "\n\n".join(ex["pages"]).strip()
    f = facts.analyse(full, path.name, kind, ex["email"])
    sens = f.pop("sensitive")
    key_ws = workspace_id
    officers = f.pop("officers")
    chunks = chunk_pages(ex["pages"]) if full else []
    ents = [p["name"] for p in f["people"]] + f["orgs"]
    digest = (f"{f['title']}. {f['doc_label']} vom {f['doc_date'] or 'unbekannt'}. Von {f['sender']}. "
              f"{f['summary']} Aktenzeichen: {', '.join(f['refs'])}. Beteiligte: {', '.join(ents)}.")
    vecs = embed.texts([embed.doc_text(f["title"], digest)] + [embed.doc_text(f["title"], c["text"]) for c in chunks])
    base = {"org": org, "workspace_id": workspace_id, "doc_id": doc_id, "title": f["title"], "doc_type": f["doc_type"],
            "doc_date": f["doc_date"], "sender": f["sender"], "embed_model": config.EMBED_MODEL}
    rows = [{"_id": f"{doc_id}:d:0", **base, "modality": "digest", "n": 0, "page": None, "text": digest,
             "entities": ents, "refs": f["refs"], "refs_norm": [facts.norm_id(r) for r in f["refs"]], "embedding": vecs[0]}]
    for i, (c, v) in enumerate(zip(chunks, vecs[1:]), 1):
        rows.append({"_id": f"{doc_id}:p:{i}", **base, "modality": "passage", "n": i, "page": c["page"], "text": c["text"],
                     "embedding": v})
    upd = {**f, "full_text": "\f".join(ex["pages"])[:200000], "pages": len(ex["pages"]), "ocr": ex["ocr"], "email": ex["email"],
           "refs_norm": [facts.norm_id(r) for r in f["refs"]], "officers": [list(o) for o in officers],
           "sensitive": {k: store.enc(v, key_ws, deterministic=(k == "iban")) for k, v in sens.items()},
           "masked": {k: facts.mask(k, v) for k, v in sens.items()}, "key_ws": key_ws,
           "status": "indexed", "indexed_at": store.now_iso(), "updated_at": store.now_iso(),
           "timings": {"ingest_ms": round((time.perf_counter() - t0) * 1000)}}

    def commit(session):  # one file, all its chunks and its containment edge, or nothing
        d.chunks.delete_many({"doc_id": doc_id}, session=session)
        if rows:
            d.chunks.insert_many(rows, session=session)
        d.documents.update_one({"_id": doc_id}, {"$set": upd}, session=session)
        if not inbox:
            d.edges.update_one({"_id": f"{workspace_id}|{doc_id}|contains"},
                               {"$set": {"org": org, "workspace_id": workspace_id, "nodes": [workspace_id, doc_id], "doc": doc_id,
                                         "kind": "contains", "weight": 3.0, "label": f["title"]}}, upsert=True, session=session)

    with store.client().start_session() as s:
        s.with_transaction(commit)
    ms = round((time.perf_counter() - t0) * 1000)
    _count(batch_id, "indexed")
    store.log("ingest", "indexed", actor, workspace_id, org=org, doc_id=doc_id, batch_id=batch_id, ms=ms, chunks=len(rows))
    return {"id": doc_id, "chunks": len(rows), "ms": ms, "title": f["title"]}


def _count(batch_id: str | None, field: str, size: int = 0) -> None:
    if not batch_id:
        return
    inc = {f"counts.{field}": 1}
    if size:
        inc["bytes"] = size
    store.db().batches.update_one({"_id": batch_id}, {"$inc": inc})


def files_under(paths: list[str]) -> list[Path]:
    out: list[Path] = []
    for p in paths:
        p = Path(p).expanduser().resolve()
        if p.is_dir():
            out += sorted(x for x in p.rglob("*") if x.is_file() and x.name not in SKIP and not x.name.startswith("."))
        elif p.is_file():
            out.append(p)
    return out


def allowed(p: Path) -> bool:
    return str(p).startswith(str(config.CORPUS)) or str(p).startswith(str(config.WORK))


def start_batch(paths: list[str], label: str = "", actor: str = "system", limit: int = 500) -> dict:
    files = [f for f in files_under(paths) if allowed(f)][:limit]
    bid = f"b_{time.strftime('%Y%m%d_%H%M%S')}"
    store.db().batches.insert_one({"_id": bid, "org": org_of(files[0]) if files else config.ORG, "label": label or "Archiv",
                                   "total": len(files), "counts": {"received": 0, "indexed": 0, "ready": 0, "duplicate": 0, "failed": 0},
                                   "bytes": 0, "started_at": store.now(), "finished_at": None, "actor": actor})
    store.log("ingest", "batch_started", actor, None, batch_id=bid, n=len(files))

    def one(f: Path):
        try:
            ingest_file(f, batch_id=bid, actor=actor)
        except Exception as e:  # one bad file must not stop the batch
            _count(bid, "failed")
            store.log("ingest", "failed", actor, None, batch_id=bid, error=type(e).__name__)

    def run():
        list(_pool.map(one, files))
        store.db().batches.update_one({"_id": bid}, {"$set": {"finished_at": store.now()}})

    threading.Thread(target=run, daemon=True).start()
    return {"batch_id": bid, "total": len(files)}


def ingest_now(path: Path, actor: str = "system", workspace_id: str | None = None) -> dict:
    """A single dropped file: its own lane, so it is read within seconds even while a batch runs."""
    return _urgent.submit(ingest_file, path, actor=actor, workspace_id=workspace_id).result()
