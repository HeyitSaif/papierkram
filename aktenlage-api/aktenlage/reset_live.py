"""Undo the live demo: remove the files from corpus/<org>/_live that were uploaded, with everything they produced.

    uv run python -m aktenlage.reset_live --target atlas|local|both

Removes, per uploaded file (found by its sha256): the document, its chunks, its GridFS original, the edges that name
it, and the agent's tasks whose proof points at it. Entities stay (a name seen once more is harmless). Only touches
documents whose bytes match a file in _live, so the seeded archive is left as it is."""
from __future__ import annotations

import argparse
import hashlib

from . import config, store


def reset(target: str) -> int:
    store.use(target)
    d = store.raw_db()
    n = 0
    for live in sorted(config.CORPUS.glob("*/_live/*")):
        sha = hashlib.sha256(live.read_bytes()).hexdigest()
        for doc in d.documents.find({"sha256": sha}, {"_id": 1, "file_id": 1}):
            did = doc["_id"]
            d.chunks.delete_many({"doc_id": did})
            d.edges.delete_many({"$or": [{"doc": did}, {"nodes": did}, {"a": did}, {"b": did}]})
            d.tasks.delete_many({"$or": [{"proof.doc_id": did}, {"proof.other_id": did}, {"item_id": did}]})
            for f in d["originals.files"].find({"metadata.doc_id": did}, {"_id": 1}):
                store.fs().delete(f["_id"])
            d.documents.delete_one({"_id": did})
            n += 1
            print(f"[{target}] removed {live.name} ({did})")
    return n


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", default="atlas", choices=["atlas", "local", "both"])
    a = ap.parse_args()
    for t in (["local", "atlas"] if a.target == "both" else [a.target]):
        print(f"[{t}] {reset(t)} live file(s) removed")
