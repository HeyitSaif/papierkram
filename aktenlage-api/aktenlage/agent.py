"""The clerk. Listens to a change stream on `documents` and, for every file that became searchable, files it into
its matter or patient, links it in the graph, turns deadlines into tasks, checks new names for conflicts and
looks for contradictions inside the file. Resumes after a restart from the token kept in `agent_state`.

Code decides facts; nothing here asks a language model."""
from __future__ import annotations

import hashlib
import json
import re
import threading
import time
from datetime import date
from pathlib import Path

from pymongo.errors import DuplicateKeyError, PyMongoError

from . import config, facts, graph, store

_stop = threading.Event()
_thread: threading.Thread | None = None
STATE = {"running": False, "processed": 0, "last": None, "target": None}


# ------------------------------------------------------------------ workspaces
def load_workspaces(root: Path | None = None) -> int:
    root = root or config.CORPUS
    n = 0
    for w in sorted(root.rglob("workspace.json")):
        ws = json.loads(w.read_text())
        org = w.parent.parent.name if w.parent.parent.name in config.ORGS else config.ORG
        ws.update({"org": org, "folder": w.parent.name})
        ws["ref_norm"] = facts.norm_id(ws.get("ref", ""))
        org_file = w.parent.parent / "org.json"
        if org_file.exists():
            o = json.loads(org_file.read_text())
            graph.OWN_PEOPLE.update([o.get("lawyer", "")] + o.get("staff", []))
        ws["party_norms"] = [graph.fold(p["name"]) for p in ws.get("parties", []) if p.get("role") != "court"]
        store.db().workspaces.replace_one({"_id": ws["_id"]}, ws, upsert=True)
        store.data_key(ws["_id"])
        graph.add_parties(ws)
        n += 1
    return n


def allowed_for(user: str, org: str) -> list[str]:
    """Ethical wall: a user sees the workspaces whose team lists them, plus the org's inbox."""
    q = {"org": org} if user.startswith("dr.") and config.USERS.get(user, {}).get("org") == org else {"org": org, "team": user}
    ids = [w["_id"] for w in store.db().workspaces.find(q, {"_id": 1})]
    return ids + [f"inbox_{org}"]


# ------------------------------------------------------------------ filing
def _match_workspace(doc: dict) -> tuple[str | None, str]:
    d = store.db()
    org = doc["org"]
    for r in doc.get("refs_norm") or []:
        w = d.workspaces.find_one({"org": org, "ref_norm": r}, {"_id": 1})
        if w:
            return w["_id"], f"court reference {r}"
    names = [graph.fold(p["name"]) for p in doc.get("people") or []] + [graph.fold(o) for o in doc.get("orgs") or []]
    if doc.get("sender"):
        names.append(graph.fold(doc["sender"]))
    names = [n for n in names if n]
    if names:
        hits = list(d.workspaces.aggregate([
            {"$match": {"org": org, "party_norms": {"$in": names}}},
            {"$project": {"n": {"$size": {"$setIntersection": ["$party_norms", names]}}, "type": 1}},
            {"$sort": {"n": -1}}, {"$limit": 2}]))
        if hits and (len(hits) == 1 or hits[0]["n"] > hits[1]["n"]) and (hits[0]["n"] >= 2 or hits[0]["type"] == "patient"):
            return hits[0]["_id"], "names of the parties"
    return None, ""


def _file(doc: dict, ws_id: str, why: str) -> None:
    d = store.db()

    def tx(s):
        d.documents.update_one({"_id": doc["_id"]}, {"$set": {"workspace_id": ws_id, "inbox": False, "filed_by": "agent",
                                                              "filed_why": why}}, session=s)
        d.chunks.update_many({"doc_id": doc["_id"]}, {"$set": {"workspace_id": ws_id}}, session=s)
        d.edges.update_one({"_id": f"{ws_id}|{doc['_id']}|contains"},
                           {"$set": {"org": doc["org"], "workspace_id": ws_id, "nodes": [ws_id, doc["_id"]], "doc": doc["_id"],
                                     "kind": "contains", "weight": 3.0, "label": doc.get("title", "")}}, upsert=True, session=s)

    with store.client().start_session() as s:
        s.with_transaction(tx)
    doc["workspace_id"] = ws_id
    task(doc, "filed", f"Filed into {ws_id}", why, status="done", kind="filed")


# ------------------------------------------------------------------ tasks
def task(doc: dict, skill: str, title: str, detail: str, *, status: str = "open", kind: str = "info", due: str | None = None,
         proof: dict | None = None, key: str = "") -> None:
    h = hashlib.sha1(f"{skill}|{key or title}".encode()).hexdigest()[:12]
    try:
        store.db().tasks.insert_one({"item_id": doc["_id"], "skill": skill, "inputs_hash": h, "org": doc["org"],
                                     "workspace_id": doc.get("workspace_id"), "title": title, "detail": detail, "kind": kind,
                                     "status": status, "due": due, "proof": proof or {"doc_id": doc["_id"], "title": doc.get("title")},
                                     "created_at": store.now()})
    except DuplicateKeyError:
        pass


def _deadlines(doc: dict) -> None:
    for dl in doc.get("deadlines") or []:
        if dl["due"] < date.today().isoformat() and dl["kind"] != "hearing":
            continue
        task(doc, "deadline", f"{dl['what']} · {date.fromisoformat(dl['due']).strftime('%d.%m.%Y')}", dl["basis"], kind="deadline",
             due=dl["due"], key=dl["due"] + dl["what"],
             proof={"doc_id": doc["_id"], "title": doc.get("title"), "quote": dl.get("quote", ""), "basis": dl["basis"]})


def _conflicts(doc: dict) -> None:
    """A new enquiry (a file nobody could place in a matter) names someone on the other side of one of our matters."""
    if not doc.get("inbox"):
        return
    names = [p["name"] for p in doc.get("people") or []]
    if doc.get("doc_type") == "email" and doc.get("sender"):
        names.append(doc["sender"])
    ws = doc.get("workspace_id")
    for n in dict.fromkeys(names):
        if graph.fold(n) in graph.OWN or any(graph.same_name(n, o) for o in graph.OWN_PEOPLE):
            continue
        res = graph.conflict_check(n, doc["org"])
        for m in res["matches"]:
            if m["matter"]["id"] == ws or m["role"] not in ("opponent", "counsel"):
                continue
            chain = " → ".join(c.get("node") or c.get("edge") for c in m["chain"])
            task(doc, "conflict", f"Possible conflict: {n}", chain, kind="conflict", key=n + m["matter"]["id"],
                 proof={"doc_id": doc["_id"], "title": doc.get("title"), "matter": m["matter"], "chain": m["chain"]})


def _transposed(a: float, b: float) -> bool:
    sa, sb = f"{a:.2f}", f"{b:.2f}"
    return a != b and len(sa) == len(sb) and sorted(sa) == sorted(sb) and sum(x != y for x, y in zip(sa, sb)) == 2


CAUSE = re.compile(r"[^.]*\bUrsache\b[^.]*\.|[^.]*\bverursacht\b[^.]*\.|[^.]*\bausgelöst\b[^.]*\.")


def _causes(text: str) -> set[str]:
    out = set()
    for s in CAUSE.findall(" ".join(text.split())):
        out |= {w for w in re.findall(r"\b[A-ZÄÖÜ][a-zäöüß]{7,}\b", s) if w not in {"Ursache", "Beklagten", "Klägerin", "Wasserschaden", "Sanierung", "Leitungen", "Ergebnis", "Mieterin", "Anschluss"}}
    return out


def _contradictions(doc: dict) -> None:
    """Inside one matter: the same amount written differently, or a different cause, between two documents."""
    ws = doc.get("workspace_id")
    if doc.get("inbox") or doc.get("doc_type") not in ("pleading", "complaint", "expert_report", "site_report", "letter"):
        return
    others = store.find("documents", {"workspace_id": ws, "_id": {"$ne": doc["_id"]},
                                      "doc_type": {"$in": ["pleading", "complaint", "expert_report", "site_report"]}},
                        "contradiction check: key documents of the matter", {"title": 1, "money": 1, "full_text": 1, "doc_type": 1, "org": 1, "workspace_id": 1})
    mine = doc.get("money") or []
    my_causes = _causes(doc.get("full_text", ""))
    for o in others:
        for a in mine:
            for b in o.get("money") or []:
                if _transposed(a, b):
                    first, second = sorted([(doc, a), (o, b)], key=lambda x: x[0]["_id"])
                    task(doc if doc["doc_type"] == "pleading" else o, "contradiction",
                         f"Amount differs: {_eur(a)} vs {_eur(b)}",
                         f"{doc['title']} says {_eur(a)}; {o['title']} says {_eur(b)}.", kind="contradiction",
                         key=f"{min(a, b)}-{max(a, b)}",
                         proof={"doc_id": doc["_id"], "title": doc["title"], "other_id": o["_id"], "other_title": o["title"],
                                "a": a, "b": b})
        theirs = _causes(o.get("full_text", ""))
        if my_causes and theirs and not (my_causes & theirs) and "pleading" in (doc["doc_type"], o["doc_type"]):
            task(doc if doc["doc_type"] == "pleading" else o, "contradiction",
                 f"Cause disputed: {', '.join(sorted(my_causes))} vs {', '.join(sorted(theirs))}",
                 f"{doc['title']} and {o['title']} name different causes.", kind="contradiction",
                 key="cause",
                 proof={"doc_id": doc["_id"], "title": doc["title"], "other_id": o["_id"], "other_title": o["title"]})


def _eur(v: float) -> str:
    return f"{v:,.2f} €".replace(",", "X").replace(".", ",").replace("X", ".")


def understand(doc_id: str) -> dict | None:
    d = store.db()
    doc = d.documents.find_one({"_id": doc_id}, {"sensitive": 0})
    if not doc or doc.get("status") != "indexed":
        return None
    t0 = time.perf_counter()
    if doc.get("inbox"):
        ws, why = _match_workspace(doc)
        if ws:
            _file(doc, ws, why)
    graph.index_document(doc)
    _deadlines(doc)
    _conflicts(doc)
    _contradictions(doc)
    d.documents.update_one({"_id": doc_id}, {"$set": {"status": "ready", "ready_at": store.now_iso(), "updated_at": store.now_iso(),
                                                      "timings.agent_ms": round((time.perf_counter() - t0) * 1000)}})
    if doc.get("batch_id"):
        d.batches.update_one({"_id": doc["batch_id"]}, {"$inc": {"counts.ready": 1}})
    store.log("agent", "understood", "agent", doc.get("workspace_id"), org=doc["org"], doc_id=doc_id)
    STATE["processed"] += 1
    STATE["last"] = store.now_iso()
    return {"id": doc_id, "workspace_id": doc.get("workspace_id")}


# ------------------------------------------------------------------ the loop
def catch_up() -> int:
    n = 0
    for doc in store.db().documents.find({"status": "indexed"}, {"_id": 1}).sort("created_at", 1):
        try:
            understand(doc["_id"])
            n += 1
        except PyMongoError:
            pass
    return n


def _loop() -> None:
    STATE["running"] = True
    pipeline = [{"$match": {"operationType": {"$in": ["update", "insert"]}, "$or": [
        {"updateDescription.updatedFields.status": "indexed"}, {"fullDocument.status": "indexed"}]}}]
    while not _stop.is_set():
        STATE["target"] = config.TARGET
        try:
            catch_up()
            st = store.db().agent_state.find_one({"_id": f"watch:{config.TARGET}"}) or {}
            with store.db().documents.watch(pipeline, resume_after=st.get("token"), max_await_time_ms=1000) as stream:
                while not _stop.is_set() and STATE["target"] == config.TARGET:
                    ch = stream.try_next()
                    if ch is None:
                        continue
                    understand(ch["documentKey"]["_id"])
                    store.db().agent_state.update_one({"_id": f"watch:{config.TARGET}"},
                                                      {"$set": {"token": stream.resume_token, "at": store.now()}}, upsert=True)
        except PyMongoError:
            store.db().agent_state.update_one({"_id": f"watch:{config.TARGET}"}, {"$unset": {"token": 1}}, upsert=True)
            time.sleep(2)
        except Exception:
            time.sleep(2)
    STATE["running"] = False


def start() -> None:
    global _thread
    if _thread and _thread.is_alive():
        return
    _stop.clear()
    _thread = threading.Thread(target=_loop, daemon=True, name="aktenlage-agent")
    _thread.start()


def stop() -> None:
    _stop.set()
