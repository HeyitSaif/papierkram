"""Fill a database target with the synthetic test corpus (never real files).

    uv run python -m aktenlage.seed --target local      # or atlas, or both
Everything under corpus/ except _live/ (those two files are dropped by hand in the demo)."""
from __future__ import annotations

import argparse
import time
from concurrent.futures import ThreadPoolExecutor

from . import agent, config, ingest, store

COLLS = ["documents", "chunks", "entities", "edges", "tasks", "batches", "workspaces", "agent_state",
         "originals.files", "originals.chunks"]


def seed(target: str, workers: int) -> None:
    store.use(target)
    t0 = time.time()
    store.ensure_schema()
    d = store.db()
    for c in COLLS:
        d[c].delete_many({})
    store.plain()["encryption"]["__keyVault"].delete_many({})
    n = agent.load_workspaces()
    files = [f for f in ingest.files_under([str(config.CORPUS)]) if "_live" not in f.parts]
    bid = f"b_seed_{time.strftime('%H%M%S')}"
    d.batches.insert_one({"_id": bid, "org": config.ORG, "label": "Archiv (Erstimport)", "total": len(files),
                          "counts": {"received": 0, "indexed": 0, "ready": 0, "duplicate": 0, "failed": 0}, "bytes": 0,
                          "started_at": store.now(), "finished_at": None, "actor": "system"})
    errors = []

    def one(f):
        try:
            ingest.ingest_file(f, batch_id=bid)
        except Exception as e:
            errors.append((f.name, repr(e)[:120]))

    with ThreadPoolExecutor(workers) as ex:
        list(ex.map(one, files))
    d.batches.update_one({"_id": bid}, {"$set": {"finished_at": store.now()}})
    t1 = time.time()
    understood = agent.catch_up()
    store.wait_search_indexes(180)
    print(f"[{target}] workspaces {n} · files {len(files)} · ingest {t1 - t0:.0f}s · agent {understood} in {time.time() - t1:.0f}s"
          f" · tasks {d.tasks.count_documents({'status': 'open'})} · errors {len(errors)}")
    for e in errors[:10]:
        print("   ", e)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="local", choices=["local", "atlas", "both"])
    ap.add_argument("--workers", type=int, default=config.WORKERS)
    a = ap.parse_args()
    for t in (["local", "atlas"] if a.target == "both" else [a.target]):
        seed(t, a.workers)
