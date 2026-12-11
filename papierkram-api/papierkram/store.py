"""SQLite schema (files, FTS5, facets, deadlines, chunks, vectors) + the in-memory numpy vector cache."""
from __future__ import annotations

import json
import sqlite3
import threading
import time
from typing import Any, Iterable

import numpy as np

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS files (
  id TEXT PRIMARY KEY,
  path TEXT UNIQUE, name TEXT, ext TEXT, mime TEXT, kind TEXT,
  size INTEGER, mtime INTEGER, sha256 TEXT,
  category TEXT, year_month TEXT, doc_date TEXT,
  title TEXT, summary TEXT, purpose TEXT, digest_path TEXT,
  verticals_json TEXT,
  full_text TEXT,
  status TEXT,
  duration_s REAL, width INTEGER, height INTEGER, pages INTEGER,
  created_at TEXT, timings_json TEXT, error TEXT
);
CREATE INDEX IF NOT EXISTS files_sha ON files(sha256);
-- column order matters for bm25() weights in search.py
CREATE VIRTUAL TABLE IF NOT EXISTS files_fts USING fts5(
  id UNINDEXED, title, refs, entities, keywords, questions, summary, items, full_text,
  tokenize = "unicode61 remove_diacritics 2"
);
CREATE TABLE IF NOT EXISTS facets (id TEXT, facet TEXT, value TEXT, norm TEXT);
CREATE INDEX IF NOT EXISTS facets_norm ON facets(norm);
CREATE INDEX IF NOT EXISTS facets_id ON facets(id);
CREATE TABLE IF NOT EXISTS deadlines (id TEXT, due TEXT, what TEXT, who TEXT, done INTEGER DEFAULT 0);
-- chunks: PDF pages, transcript segments (with start_s) and long-text windows; the seek-to-hit source
CREATE TABLE IF NOT EXISTS chunks (id TEXT, chunk INTEGER, start_s REAL, end_s REAL, page INTEGER, text TEXT);
CREATE INDEX IF NOT EXISTS chunks_id ON chunks(id);
-- vectors: EmbeddingGemma 2, 768-d float32. modality: text (digest) | chunk | image | audio
CREATE TABLE IF NOT EXISTS vectors (id TEXT, modality TEXT, chunk INTEGER, start_s REAL, end_s REAL, vec BLOB);
CREATE INDEX IF NOT EXISTS vectors_id ON vectors(id);
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT);
-- v2 proactive cards (V2_PLAN.md; DraftCard in API_GUIDE.md §4d); the card itself is card_json
CREATE TABLE IF NOT EXISTS drafts (draft_id TEXT PRIMARY KEY, item_id TEXT, case_id TEXT, skill TEXT, status TEXT,
  due TEXT, inputs_hash TEXT, user_edited INTEGER DEFAULT 0, card_json TEXT, created_at TEXT, updated_at TEXT);
CREATE INDEX IF NOT EXISTS drafts_item ON drafts(item_id);
-- links between files with the reason and the line that proves it (memory.py)
CREATE TABLE IF NOT EXISTS links (src TEXT, dst TEXT, kind TEXT, why TEXT, weight REAL, passage TEXT, PRIMARY KEY (src, dst));
CREATE INDEX IF NOT EXISTS links_src ON links(src);
"""

_lock = threading.RLock()
_conn: sqlite3.Connection | None = None


def conn() -> sqlite3.Connection:
    global _conn
    if _conn is None:
        config.ensure_dirs()
        c = sqlite3.connect(config.DB_PATH, check_same_thread=False, isolation_level=None)
        c.row_factory = sqlite3.Row
        c.execute("PRAGMA journal_mode=WAL")
        c.execute("PRAGMA synchronous=NORMAL")
        c.executescript(SCHEMA)
        c.execute("INSERT OR REPLACE INTO meta VALUES ('schema', '1')")
        c.execute("INSERT OR REPLACE INTO meta VALUES ('embed_dim', ?)", (str(config.EMBED_DIM),))
        _conn = c
    return _conn


def reset_connection() -> None:
    """For tests: point at a fresh DB after config.DB_PATH changed."""
    global _conn
    with _lock:
        if _conn is not None:
            _conn.close()
        _conn = None
        VECS.clear()


def q(sql: str, args: Iterable[Any] = ()) -> list[sqlite3.Row]:
    with _lock:
        return conn().execute(sql, tuple(args)).fetchall()


def q1(sql: str, args: Iterable[Any] = ()) -> sqlite3.Row | None:
    rows = q(sql, args)
    return rows[0] if rows else None


def x(sql: str, args: Iterable[Any] = ()) -> None:
    with _lock:
        conn().execute(sql, tuple(args))


def tx(statements: list[tuple[str, tuple]]) -> None:
    with _lock:
        c = conn()
        c.execute("BEGIN")
        try:
            for sql, args in statements:
                c.execute(sql, args)
            c.execute("COMMIT")
        except Exception:
            c.execute("ROLLBACK")
            raise


def now_iso() -> str:
    return time.strftime("%Y-%m-%dT%H:%M:%S%z")


def get_file(item_id: str) -> dict | None:
    r = q1("SELECT * FROM files WHERE id=?", (item_id,))
    return dict(r) if r else None


def verticals(row: dict) -> dict:
    try:
        return json.loads(row.get("verticals_json") or "{}")
    except json.JSONDecodeError:
        return {}


# ---------------------------------------------------------------- vector cache
class VectorCache:
    """One float32 matrix per modality, rebuilt lazily from the vectors table.

    At hackathon scale (< 5,000 vectors x 768 dims = 15 MB) a brute-force matrix product is < 1 ms.
    """

    def __init__(self) -> None:
        self._m: dict[str, tuple[np.ndarray, list[dict]]] = {}
        self._dirty = True

    def clear(self) -> None:
        self._m = {}
        self._dirty = True

    def mark_dirty(self) -> None:
        self._dirty = True

    def _rebuild(self) -> None:
        rows = q("SELECT id, modality, chunk, start_s, end_s, vec FROM vectors")
        groups: dict[str, list] = {}
        for r in rows:
            groups.setdefault(r["modality"], []).append(r)
        m = {}
        for mod, rs in groups.items():
            mat = np.stack([np.frombuffer(r["vec"], dtype=np.float32) for r in rs])
            meta = [{"id": r["id"], "chunk": r["chunk"], "start_s": r["start_s"], "end_s": r["end_s"]} for r in rs]
            m[mod] = (mat, meta)
        self._m = m
        self._dirty = False

    def get(self, modality: str) -> tuple[np.ndarray, list[dict]] | None:
        with _lock:
            if self._dirty:
                self._rebuild()
            return self._m.get(modality)

    def count(self) -> int:
        with _lock:
            if self._dirty:
                self._rebuild()
            return sum(len(v[1]) for v in self._m.values())


VECS = VectorCache()


def put_vectors(item_id: str, modality: str, vecs: list[tuple[np.ndarray, int, float | None, float | None]]) -> None:
    """Replace one item's vectors of one modality. vecs: (vector, chunk, start_s, end_s)."""
    stmts: list[tuple[str, tuple]] = [("DELETE FROM vectors WHERE id=? AND modality=?", (item_id, modality))]
    for v, chunk, s, e in vecs:
        stmts.append(("INSERT INTO vectors VALUES (?,?,?,?,?,?)",
                      (item_id, modality, chunk, s, e, np.asarray(v, dtype=np.float32).tobytes())))
    tx(stmts)
    VECS.mark_dirty()


def delete_item(item_id: str) -> None:
    tx([(f"DELETE FROM {t} WHERE id=?", (item_id,)) for t in ("files", "files_fts", "facets", "deadlines", "chunks", "vectors")])
    VECS.mark_dirty()
