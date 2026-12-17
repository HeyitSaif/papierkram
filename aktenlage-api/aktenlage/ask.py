"""Ask the files. Sources come from hybrid search plus what the agent already found (tasks). The local chat model
(llama.cpp on this machine) writes the answer from those sources only; without it, the answer is the sources."""
from __future__ import annotations

import re

import httpx

from . import config, search, store

SYSTEM = ("Du bist Aktenlage, die Akten-Assistenz einer Kanzlei bzw. Praxis. Antworte nur aus den nummerierten Quellen. "
          "Belege jede Aussage mit [n]. Keine Rechtsberatung, keine Diagnose: du ordnest, was in den Akten steht. "
          "Wenn die Quellen etwas nicht hergeben, sag das. Antworte in der Sprache der Frage, knapp, in 2 bis 5 Punkten.")


def chat_healthy() -> bool:
    try:
        return httpx.get(f"{config.CHAT_URL}/health", timeout=1.5).status_code == 200
    except httpx.HTTPError:
        return False


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+", " ".join(text.split())) if 20 < len(s.strip()) < 400]


def _best_sentence(text: str, q: str) -> str:
    words = {w[:6] for w in re.findall(r"\w{4,}", q.lower())}
    best, score = "", -1
    for s in _sentences(text):
        sc = sum(1 for w in words if w in s.lower())
        if sc > score:
            best, score = s, sc
    return best or text[:220]


def ask(q: str, org: str, allowed: list[str], workspace_id: str | None = None, use_model: bool = True) -> dict:
    hits = search.hybrid(q, org, allowed, workspace_id, limit=8)
    found = []
    if workspace_id:
        found = store.find("tasks", {"workspace_id": workspace_id, "status": "open", "kind": {"$in": ["contradiction", "deadline", "conflict"]}},
                           "what the agent already found in this file", sort=[("kind", 1), ("due", 1)], limit=6)
    sources = []
    for h in hits:
        sources.append({"n": len(sources) + 1, "doc_id": h["doc_id"], "title": h["title"], "page": h.get("page"),
                        "date": h.get("doc_date"), "quote": _best_sentence(h["text"], q), "why": h.get("why", {})})
    for t in found:
        sources.append({"n": len(sources) + 1, "doc_id": (t.get("proof") or {}).get("doc_id"), "title": t["title"], "page": None,
                        "date": t.get("due"), "quote": t["detail"], "why": {"agent": t["kind"]}})
    model, answer = None, None
    if use_model and sources and chat_healthy():
        ctx = "\n".join(f"[{s['n']}] {s['title']} ({s['date'] or 'ohne Datum'}{', S. ' + str(s['page']) if s['page'] else ''}): {s['quote']}"
                        for s in sources)
        try:
            r = httpx.post(f"{config.CHAT_URL}/v1/chat/completions", timeout=90, json={
                "model": config.CHAT_MODEL, "temperature": 0.2, "max_tokens": 600,
                "chat_template_kwargs": {"enable_thinking": False},
                "messages": [{"role": "system", "content": SYSTEM}, {"role": "user", "content": f"Quellen:\n{ctx}\n\nFrage: {q}"}]})
            r.raise_for_status()
            answer = re.sub(r"<think>.*?</think>", "", r.json()["choices"][0]["message"]["content"], flags=re.S).strip()
            model = config.CHAT_MODEL
        except (httpx.HTTPError, KeyError):
            answer = None
    if answer is None:
        lines = [f"- {s['quote']} [{s['n']}]" for s in sources[:5]]
        answer = "\n".join(lines) if lines else "Dazu steht nichts in den Akten, auf die Sie Zugriff haben."
        model = "extractive (no chat model running)"
    store.log("ask", "asked", "user", workspace_id, org=org, n_sources=len(sources))
    return {"question": q, "answer": answer, "sources": sources, "model": model,
            "disclaimer": "Organises what the files say; it gives no legal or medical advice."}
