"""MongoDB: one client, the schema (collections, validators, indexes, search indexes), traced aggregations,
GridFS, the audit time series and client-side field level encryption with one data key per workspace."""
from __future__ import annotations

import contextvars
import json
import os
import secrets
import threading
import time
from datetime import datetime, timezone
from typing import Any

import gridfs
from bson.binary import STANDARD, Binary
from bson.codec_options import CodecOptions
from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.collation import Collation
from pymongo.encryption import Algorithm, ClientEncryption
from pymongo.encryption_options import AutoEncryptionOpts
from pymongo.errors import CollectionInvalid, OperationFailure
from pymongo.operations import IndexModel, SearchIndexModel

from . import config

KEY_VAULT = "encryption.__keyVault"
_lock = threading.RLock()
_client: MongoClient | None = None
_plain: MongoClient | None = None
_ce: ClientEncryption | None = None
_trace: contextvars.ContextVar[list | None] = contextvars.ContextVar("trace", default=None)


# ------------------------------------------------------------------ client and encryption
def master_key() -> bytes:
    p = config.KMS_KEY_PATH
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(secrets.token_bytes(96))
        os.chmod(p, 0o600)
    return p.read_bytes()


def kms() -> dict:
    return {"local": {"key": master_key()}}


def client() -> MongoClient:
    """The application client: reads decrypt by themselves; writes are encrypted explicitly (works on Community)."""
    global _client
    with _lock:
        if _client is None:
            opts = AutoEncryptionOpts(kms(), KEY_VAULT, bypass_auto_encryption=True)
            _client = MongoClient(config.MONGODB_URI, auto_encryption_opts=opts, tz_aware=True,
                                  uuidRepresentation="standard", appname="aktenlage")
        return _client


def use(target: str) -> dict:
    """Switch the whole app to another database target (local container or Atlas). Clients are rebuilt."""
    global _client, _plain, _ce
    t = config.TARGETS.get(target)
    if not t or not t["uri"]:
        raise ValueError(f"unknown or unconfigured target: {target}")
    with _lock:
        for c in (_ce, _client, _plain):
            try:
                c and c.close()
            except Exception:
                pass
        _client = _plain = _ce = None
        config.TARGET, config.MONGODB_URI = target, t["uri"]
    return target_info()


def target_info() -> dict:
    t = config.TARGETS[config.TARGET]
    return {"target": config.TARGET, "label": t["label"], "where": t["where"], "cloud": t["cloud"],
            "available": [k for k, v in config.TARGETS.items() if v["uri"]]}


def plain() -> MongoClient:
    """A client without encryption: what an attacker with database access would see."""
    global _plain
    with _lock:
        if _plain is None:
            _plain = MongoClient(config.MONGODB_URI, tz_aware=True, uuidRepresentation="standard", appname="aktenlage-raw")
        return _plain


def db():
    return client()[config.MONGODB_DB]


def raw_db():
    return plain()[config.MONGODB_DB]


def ce() -> ClientEncryption:
    global _ce
    with _lock:
        if _ce is None:
            _ce = ClientEncryption(kms(), KEY_VAULT, plain(), CodecOptions(uuid_representation=STANDARD))
        return _ce


def data_key(workspace_id: str):
    alt = f"ws:{workspace_id}"
    k = ce().get_key_by_alt_name(alt)
    return k["_id"] if k else ce().create_data_key("local", key_alt_names=[alt])


def enc(value: Any, workspace_id: str, deterministic: bool = False) -> Binary:
    data_key(workspace_id)
    alg = Algorithm.AEAD_AES_256_CBC_HMAC_SHA_512_Deterministic if deterministic else Algorithm.AEAD_AES_256_CBC_HMAC_SHA_512_Random
    return ce().encrypt(value, alg, key_alt_name=f"ws:{workspace_id}")


def shred(workspace_id: str) -> bool:
    """Destroy a workspace's data key: its encrypted fields become unreadable everywhere, backups included."""
    k = ce().get_key_by_alt_name(f"ws:{workspace_id}")
    if not k:
        return False
    ce().delete_key(k["_id"])
    return True


# ------------------------------------------------------------------ helpers
def now() -> datetime:
    return datetime.now(timezone.utc)


def now_iso() -> str:
    return now().isoformat(timespec="seconds")


def fs(bucket: str = "originals") -> gridfs.GridFSBucket:
    return gridfs.GridFSBucket(db(), bucket_name=bucket)


def _short(x: Any) -> Any:
    """Vectors become "[768 floats]" so the trace stays readable."""
    if isinstance(x, list):
        if len(x) > 16 and all(isinstance(v, float) for v in x[:16]):
            return f"[{len(x)} floats]"
        return [_short(v) for v in x]
    if isinstance(x, dict):
        return {k: _short(v) for k, v in x.items()}
    if isinstance(x, datetime):
        return x.isoformat()
    return x if isinstance(x, (str, int, float, bool, type(None))) else str(x)


def trace_start() -> list:
    t: list = []
    _trace.set(t)
    return t


def trace_add(coll: str, label: str, pipeline: Any, ms: float, n: int, kind: str = "aggregate") -> None:
    t = _trace.get()
    if t is not None:
        t.append({"collection": coll, "label": label, "kind": kind, "pipeline": _short(pipeline), "ms": round(ms, 1), "n": n})


def agg(coll: str, pipeline: list, label: str = "", **kw) -> list[dict]:
    t0 = time.perf_counter()
    rows = list(db()[coll].aggregate(pipeline, **kw))
    trace_add(coll, label, pipeline, (time.perf_counter() - t0) * 1000, len(rows))
    return rows


def find(coll: str, flt: dict, label: str = "", projection: dict | None = None, sort=None, limit: int = 0, **kw) -> list[dict]:
    t0 = time.perf_counter()
    cur = db()[coll].find(flt, projection, **kw)
    if sort:
        cur = cur.sort(sort)
    if limit:
        cur = cur.limit(limit)
    rows = list(cur)
    q = {"filter": flt}
    if sort:
        q["sort"] = sort
    trace_add(coll, label, q, (time.perf_counter() - t0) * 1000, len(rows), kind="find")
    return rows


def log(kind: str, action: str, actor: str = "system", workspace_id: str | None = None, **fields) -> None:
    """Audit event (time series). Ids only: never names, query text or contents."""
    try:
        db().audit.insert_one({"ts": now(), "meta": {"org": fields.pop("org", config.ORG), "workspace_id": workspace_id,
                                                     "actor": actor, "kind": kind}, "action": action, **fields})
    except Exception:
        pass


def to_json(x: Any) -> Any:
    if isinstance(x, dict):
        return {k: to_json(v) for k, v in x.items()}
    if isinstance(x, list):
        return [to_json(v) for v in x]
    if isinstance(x, datetime):
        return x.isoformat()
    if isinstance(x, Binary):
        return f"Binary({x.subtype})"
    if isinstance(x, (str, int, float, bool, type(None))):
        return x
    return str(x)


# ------------------------------------------------------------------ schema
DOC_VALIDATOR = {"$jsonSchema": {
    "bsonType": "object",
    "required": ["_id", "org", "name", "kind", "sha256", "status", "created_at"],
    "properties": {
        "sha256": {"bsonType": "string", "pattern": "^[a-f0-9]{64}$"},
        "kind": {"enum": ["image", "pdf", "audio", "video", "text", "email", "other"]},
        "status": {"enum": ["received", "indexed", "ready", "needs_review", "trashed"]},
        "deadlines": {"bsonType": "array", "items": {"bsonType": "object", "required": ["due", "what"],
                      "properties": {"due": {"bsonType": "string", "pattern": "^\\d{4}-\\d{2}-\\d{2}"}}}},
        "sensitive": {"bsonType": "object", "additionalProperties": {"bsonType": "binData"}},
    }}}
EDGE_VALIDATOR = {"$jsonSchema": {
    "bsonType": "object", "required": ["nodes", "kind", "weight"],
    "properties": {"nodes": {"bsonType": "array", "minItems": 2, "maxItems": 2, "items": {"bsonType": "string"}},
                   "weight": {"bsonType": ["double", "int"], "minimum": 0}}}}

VEC_INDEX = {"fields": [
    {"type": "vector", "path": "embedding", "numDimensions": config.EMBED_DIM, "similarity": "cosine"},
    {"type": "filter", "path": "workspace_id"},
    {"type": "filter", "path": "org"},
    {"type": "filter", "path": "modality"},
    {"type": "filter", "path": "doc_id"},
]}
TEXT_INDEX = {"mappings": {"dynamic": False, "fields": {
    "title": [{"type": "string", "analyzer": "lucene.german"},
              {"type": "autocomplete", "tokenization": "edgeGram", "minGrams": 2, "maxGrams": 15, "foldDiacritics": True}],
    "text": {"type": "string", "analyzer": "lucene.german", "multi": {"en": {"type": "string", "analyzer": "lucene.english"}}},
    "entities": {"type": "string", "analyzer": "lucene.standard"},
    "refs": {"type": "string", "analyzer": "lucene.whitespace"},
    "workspace_id": {"type": "token"}, "org": {"type": "token"}, "modality": {"type": "token"},
    "doc_type": {"type": "token"},
}}}
NAMES_INDEX = {"mappings": {"dynamic": False, "fields": {
    "name": [{"type": "string", "analyzer": "lucene.standard"},
             {"type": "autocomplete", "tokenization": "edgeGram", "minGrams": 2, "maxGrams": 15, "foldDiacritics": True}],
    "aliases": {"type": "string", "analyzer": "lucene.standard"},
    "org": {"type": "token"}, "type": {"type": "token"},
}}}


def _create(name: str, **opts) -> None:
    try:
        db().create_collection(name, **opts)
    except CollectionInvalid:
        if "validator" in opts:
            db().command("collMod", name, validator=opts["validator"], validationLevel="strict", validationAction="error")


def ensure_schema(search_indexes: bool = True) -> dict:
    d = db()
    _create("documents", validator=DOC_VALIDATOR, validationLevel="strict", validationAction="error")
    _create("edges", validator=EDGE_VALIDATOR)
    for c in ("workspaces", "chunks", "entities", "tasks", "batches", "agent_state"):
        _create(c)
    if "audit" not in d.list_collection_names():
        d.create_collection("audit", timeseries={"timeField": "ts", "metaField": "meta", "granularity": "seconds"},
                            expireAfterSeconds=189216000)  # six years
    de = Collation(locale="de", strength=1)
    d.documents.create_indexes([
        IndexModel([("org", 1), ("sha256", 1)], unique=True),
        IndexModel([("workspace_id", 1), ("doc_date", -1)]),
        IndexModel([("status", 1), ("updated_at", 1)]),
        IndexModel([("refs_norm", 1)]),
        IndexModel([("deadlines.due", 1)]),
        IndexModel([("workspace_id", 1), ("title", 1)], collation=de, name="title_de"),
    ])
    d.chunks.create_indexes([IndexModel([("doc_id", 1), ("modality", 1), ("n", 1)]), IndexModel([("refs_norm", 1)])])
    d.edges.create_indexes([IndexModel([("nodes", 1), ("weight", -1)]), IndexModel([("entity", 1), ("doc", 1)]),
                            IndexModel([("workspace_id", 1)])])
    d.entities.create_indexes([IndexModel([("org", 1), ("type", 1), ("norm", 1)], unique=True)])
    d.tasks.create_indexes([IndexModel([("item_id", 1), ("skill", 1), ("inputs_hash", 1)], unique=True),
                            IndexModel([("workspace_id", 1), ("status", 1), ("due", 1)])])
    d.workspaces.create_indexes([IndexModel([("org", 1), ("ref", 1)])])
    d.batches.create_indexes([IndexModel([("finished_at", 1)], expireAfterSeconds=604800)])
    d.audit.create_index([("meta.workspace_id", 1), ("ts", -1)])
    plain()["encryption"]["__keyVault"].create_index("keyAltNames", unique=True,
                                                    partialFilterExpression={"keyAltNames": {"$exists": True}})
    if search_indexes:
        ensure_search_indexes()
    return {"collections": sorted(d.list_collection_names())}


def ensure_search_indexes() -> None:
    want = [("chunks", "vec", "vectorSearch", VEC_INDEX), ("chunks", "text", "search", TEXT_INDEX),
            ("entities", "names", "search", NAMES_INDEX)]
    for coll, name, typ, definition in want:
        have = {i["name"]: i for i in db()[coll].list_search_indexes()}
        if name in have:
            if json.dumps(have[name].get("latestDefinition", {}), sort_keys=True) != json.dumps(definition, sort_keys=True):
                try:
                    db()[coll].update_search_index(name, definition)
                except OperationFailure:
                    pass
            continue
        db()[coll].create_search_index(SearchIndexModel(definition=definition, name=name, type=typ))


def search_index_status() -> list[dict]:
    out = []
    for coll in ("chunks", "entities"):
        for i in db()[coll].list_search_indexes():
            out.append({"collection": coll, "name": i["name"], "type": i.get("type", "vectorSearch" if i["name"] == "vec" else "search"),
                        "status": i.get("status"), "queryable": i.get("queryable"), "docs": i.get("numDocs")})
    return out


def wait_search_indexes(timeout: float = 120) -> bool:
    t0 = time.time()
    while time.time() - t0 < timeout:
        st = search_index_status()
        if len(st) >= 3 and all(s["queryable"] or s["status"] == "READY" for s in st):
            return True
        time.sleep(2)
    return False


def server_info() -> dict:
    h = client().admin.command("hello")
    b = client().admin.command("buildInfo")
    host = config.MONGODB_URI.split("@")[-1].split("/")[0].split("?")[0]
    return {"version": b.get("version"), "replica_set": h.get("setName"), "host": host,
            "self_hosted": not config.TARGETS[config.TARGET]["cloud"], "db": config.MONGODB_DB, **target_info()}
