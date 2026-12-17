"""The knowledge graph inside MongoDB: `entities` are nodes, `edges` are links with the sentence that proves them.
Traversal is $graphLookup; the conflict check starts from a name found by MongoDB Search."""
from __future__ import annotations

import re
import unicodedata

from . import config, store

OWN = {"kanzlei hartmann", "praxis dr kruger", "praxis dr krueger"}
OWN_PEOPLE: set[str] = set()
WEIGHT = {"ref": 3.0, "officer_of": 3.0, "party": 3.0, "contains": 3.0, "sender": 2.0, "org": 1.5, "person": 1.5, "court": 1.0}


def fold(s: str) -> str:
    s = s.lower().replace("ß", "ss").replace("ä", "a").replace("ö", "o").replace("ü", "u")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    s = re.sub(r"\b(dr|dipl-ing|dipl ing|ra|rain|herr|frau)\b\.?", " ", s)
    return " ".join(re.sub(r"[^a-z0-9 ]", " ", s).split())


def etype(name: str, hint: str = "") -> str:
    if hint in ("person", "org", "court", "ref"):
        return hint
    if re.search(r"\b(Landgericht|Amtsgericht|Arbeitsgericht|Oberlandesgericht)\b", name):
        return "court"
    if re.search(r"(GmbH|AG|e\.V\.|B\.V\.|KG|eG|SE|Versicherung)\b", name):
        return "org"
    return "person"


def entity(org: str, name: str, typ: str = "", inc: int = 1) -> str | None:
    norm = fold(name)
    if not norm or norm in OWN or len(norm) < 3:
        return None
    t = etype(name, typ)
    eid = f"e_{t}_{norm.replace(' ', '-')}"[:80]
    store.db().entities.update_one({"_id": eid}, {"$setOnInsert": {"org": org, "type": t, "name": name, "norm": norm, "aliases": []},
                                                  "$inc": {"doc_count": inc}}, upsert=True)
    return eid


def link(org: str, ws: str | None, a: str, b: str, kind: str, label: str, why: str = "", passage: str = "",
         role: str | None = None, doc: str | None = None, ent: str | None = None, weight: float | None = None) -> None:
    store.db().edges.update_one(
        {"_id": f"{a}|{b}|{kind}"},
        {"$set": {"org": org, "workspace_id": ws, "nodes": [a, b], "kind": kind, "label": label, "why": why,
                  "passage": passage[:400], "role": role, "doc": doc, "entity": ent,
                  "weight": float(weight if weight is not None else WEIGHT.get(kind, 1.0)), "hub": False}}, upsert=True)


def index_document(doc: dict) -> int:
    """Entities and edges for one understood document. Idempotent (upserts on fixed ids)."""
    org, ws, did = doc["org"], doc.get("workspace_id"), doc["_id"]
    n = 0
    text = " ".join((doc.get("full_text") or "").split())

    def proof(name: str) -> str:
        i = text.find(name)
        if i < 0:
            return ""
        s = max(text.rfind(".", 0, i) + 1, i - 160)
        e = text.find(".", i)
        return text[s:(e + 1 if 0 < e < i + 220 else i + 160)].strip()

    for p in doc.get("people") or []:
        if eid := entity(org, p["name"], "person"):
            link(org, ws, did, eid, "mentions", p["name"], why=p["role"], passage=proof(p["name"]), doc=did, ent=eid,
                 weight=2.0 if p["role"] in ("witness", "officer", "patient") else 1.5)
            n += 1
    for o in doc.get("orgs") or []:
        if eid := entity(org, o):
            link(org, ws, did, eid, "mentions", o, passage=proof(o), doc=did, ent=eid, weight=1.5)
            n += 1
    for r in doc.get("refs") or []:
        if eid := entity(org, r, "ref"):
            link(org, ws, did, eid, "ref", r, passage=proof(r), doc=did, ent=eid)
    for o, person, line in doc.get("officers") or []:
        a, b = entity(org, o, inc=0), entity(org, person, "person", inc=0)
        if a and b:
            link(org, ws, b, a, "officer_of", f"{person} · Geschäftsführung {o}", why="managing director of", passage=line, doc=did)
            n += 1
    return n


def add_parties(ws: dict) -> None:
    for p in ws.get("parties") or []:
        if eid := entity(ws["org"], p["name"], p.get("type", ""), inc=0):
            link(ws["org"], ws["_id"], ws["_id"], eid, "party", p["name"], why=p["role"], role=p["role"],
                 passage=f"{p['name']} · {p['role']} in {ws['ref']} {ws['title']}")


# ------------------------------------------------------------------ queries
def _close(a: str, b: str) -> bool:
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1 or len(a) < 4:
        return False
    if len(a) == len(b):
        return sum(x != y for x, y in zip(a, b)) <= 1
    s, l = sorted((a, b), key=len)
    return any(l[:i] + l[i + 1:] == s for i in range(len(l)))


def same_name(query: str, name: str) -> bool:
    """Every word of the query (titles dropped) matches a word of the name, allowing one typo."""
    q = [t for t in fold(query).split() if len(t) >= 3]
    n = fold(name).split()
    return bool(q) and all(any(_close(t, u) for u in n) for t in q)


def conflict_check(name: str, org: str) -> dict:
    pipe = [
        {"$search": {"index": "names", "compound": {
            "filter": [{"equals": {"path": "org", "value": org}}],
            "should": [{"autocomplete": {"query": name, "path": "name", "fuzzy": {"maxEdits": 1}}},
                       {"text": {"query": name, "path": ["name", "aliases"], "fuzzy": {"maxEdits": 1}}}],
            "minimumShouldMatch": 1}}},
        {"$limit": 4},
        {"$addFields": {"score": {"$meta": "searchScore"}}},
        {"$graphLookup": {"from": "edges", "startWith": "$_id", "connectFromField": "nodes", "connectToField": "nodes",
                          "maxDepth": 2, "depthField": "hop", "as": "trail",
                          "restrictSearchWithMatch": {"org": org, "kind": {"$in": ["party", "officer_of"]}}}},
        {"$set": {"parties": {"$filter": {"input": "$trail", "cond": {"$and": [
            {"$eq": ["$$this.kind", "party"]}, {"$ne": ["$$this.role", "court"]}]}}}}},
        {"$match": {"parties.0": {"$exists": True}}},
        {"$lookup": {"from": "workspaces", "localField": "parties.workspace_id", "foreignField": "_id", "as": "matters",
                     "pipeline": [{"$project": {"title": 1, "ref": 1, "type": 1}}]}},
        {"$project": {"name": 1, "type": 1, "score": 1, "matters": 1, "parties": {"workspace_id": 1, "role": 1, "hop": 1, "nodes": 1, "label": 1},
                      "trail": {"nodes": 1, "kind": 1, "hop": 1, "why": 1, "passage": 1, "label": 1, "role": 1}}},
    ]
    rows = store.agg("entities", pipe, "conflict check: $search names → $graphLookup edges")
    hits = []
    for r in rows:
        if not same_name(name, r["name"]):
            continue
        mats = {m["_id"]: m for m in r["matters"]}
        for p in r["parties"]:
            m = mats.get(p["workspace_id"])
            if not m:
                continue
            chain = [{"node": r["name"], "kind": r["type"]}]
            if p["hop"] > 0:  # person → officer_of → organisation → party → matter
                via = next((t for t in r["trail"] if t["kind"] == "officer_of" and r["_id"] in t["nodes"]), None)
                other = [n for n in via["nodes"] if n != r["_id"]][0] if via else None
                if not other or other not in p["nodes"]:
                    continue
                chain += [{"edge": "managing director of", "proof": via.get("passage", "")}, {"node": p["label"], "kind": "org"}]
            chain += [{"edge": f"{p['role']} in", "proof": ""}, {"node": f"{m['ref']} · {m['title']}", "kind": "matter", "id": m["_id"]}]
            hits.append({"entity": r["name"], "matter": {"id": m["_id"], "title": m["title"], "ref": m["ref"]},
                         "role": p["role"], "hops": p["hop"] + 1, "chain": chain})
    seen, out = set(), []
    for h in sorted(hits, key=lambda h: h["hops"]):
        k = (h["matter"]["id"], h["role"])
        if k not in seen:
            seen.add(k)
            out.append(h)
    return {"name": name, "matches": out}


def graph_for(ws_id: str, allowed: list[str]) -> dict:
    pipe = [
        {"$match": {"_id": ws_id, "_id_allowed": {"$exists": False}}},
        {"$graphLookup": {"from": "edges", "startWith": "$_id", "connectFromField": "nodes", "connectToField": "nodes",
                          "maxDepth": 1, "depthField": "hop", "as": "edges",
                          "restrictSearchWithMatch": {"$or": [{"workspace_id": {"$in": allowed}}, {"kind": "officer_of"}],
                                                      "hub": {"$ne": True}, "weight": {"$gte": 1.5}}}},
        {"$project": {"title": 1, "ref": 1, "edges": {"_id": 1, "nodes": 1, "kind": 1, "role": 1, "label": 1, "why": 1, "weight": 1, "hop": 1, "doc": 1, "entity": 1, "passage": 1}}},
    ]
    rows = store.agg("workspaces", pipe, "graph: $graphLookup edges around the matter (2 hops)")
    if not rows:
        return {"nodes": [], "links": []}
    w = rows[0]
    edges = w["edges"]
    ids = {n for e in edges for n in e["nodes"]}
    ents = {e["_id"]: e for e in store.find("entities", {"_id": {"$in": [i for i in ids if i.startswith("e_")]}}, "graph: entity names")}
    docs = {d["_id"]: d for d in store.find("documents", {"_id": {"$in": [i for i in ids if i.startswith("f_")]}}, "graph: document titles",
                                            {"title": 1, "doc_type": 1, "doc_date": 1})}
    # keep entities shared by two documents, or parties, or officers
    deg: dict[str, int] = {}
    for e in edges:
        if e["kind"] in ("mentions", "ref"):
            for n in e["nodes"]:
                if n.startswith("e_"):
                    deg[n] = deg.get(n, 0) + 1
    keep_e = {n for n, c in deg.items() if c >= 3} | {e["nodes"][1] for e in edges if e["kind"] == "party"}
    keep_e |= {n for e in edges if e["kind"] == "officer_of" for n in e["nodes"]}
    nodes = [{"id": ws_id, "type": "matter", "label": w["ref"], "sub": w["title"]}]
    for i in keep_e:
        if i in ents and ents[i]["type"] != "ref":
            nodes.append({"id": i, "type": ents[i]["type"], "label": ents[i]["name"], "sub": ""})
    key_docs = [d for d in docs.values() if d.get("doc_type") in ("complaint", "pleading", "expert_report", "summons", "court_order", "site_report", "termination", "contract")]
    for d in key_docs[:6]:
        nodes.append({"id": d["_id"], "type": "doc", "label": d["title"], "sub": d.get("doc_date") or ""})
    have = {n["id"] for n in nodes}
    links = []
    for e in edges:
        a, b = e["nodes"]
        if a in have and b in have and a != b:
            links.append({"a": a, "b": b, "kind": e["kind"], "role": e.get("role"), "why": e.get("why"), "weight": e["weight"],
                          "passage": e.get("passage", "")})
    # officers of parties (the conflict path) come from a second hop
    for oe in store.find("edges", {"kind": "officer_of", "nodes": {"$in": list(have)}}, "graph: officers of the parties"):
        a, b = oe["nodes"]
        for x in (a, b):
            if x not in have and x in ents or (x not in have and x.startswith("e_")):
                ent = ents.get(x) or store.db().entities.find_one({"_id": x})
                if ent:
                    nodes.append({"id": x, "type": ent["type"], "label": ent["name"], "sub": "managing director"})
                    have.add(x)
        links.append({"a": a, "b": b, "kind": "officer_of", "role": None, "why": "managing director of", "weight": 3.0,
                      "passage": oe.get("passage", "")})
    return {"nodes": nodes, "links": links}
