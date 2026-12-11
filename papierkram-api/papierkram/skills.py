"""Skills as folders (V2_PLAN.md §3, Agent Skills format): papierkram-api/skills/<name>/SKILL.md + templates/.
A skill's SKILL.md says when it applies, its slots, checks and outputs; the code that builds its card lives in
proactive.py (BUILDERS). A skill without a folder is switched off; templates are read from the folder, so the wording
of a letter changes without touching code.

    GET  /skills          the skills found, with their front matter
    POST /skills/reload   read the folders again (after editing a SKILL.md or a template)
"""
from __future__ import annotations

import logging
import re
import threading
from pathlib import Path

from fastapi import APIRouter, HTTPException

log = logging.getLogger("papierkram.skills")
router = APIRouter(tags=["skills"])
ROOT = Path(__file__).resolve().parents[1] / "skills"
_lock = threading.Lock()
_skills: dict[str, dict] | None = None


def _front(text: str) -> dict:
    """The YAML front matter subset we use: `key: value` and one level of nested `metadata:` keys."""
    m = re.match(r"^---\n(.*?)\n---\n?(.*)$", text, re.S)
    if not m:
        return {"body": text}
    out: dict = {"body": m.group(2).strip()}
    parent = None
    for line in m.group(1).splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        kv = re.match(r"^(\s*)([A-Za-z_][\w-]*):\s*(.*)$", line)
        if not kv:
            continue
        indent, key, val = kv.groups()
        val = val.strip().strip('"')
        if indent and parent is not None:
            out[parent][key] = [x.strip() for x in val.split(",")] if key in ("slots", "checks", "outputs") else val
        elif not val:
            parent = key
            out[key] = {}
        else:
            parent = None
            out[key] = val
    return out


def load() -> dict[str, dict]:
    global _skills
    with _lock:
        found = {}
        for p in sorted(ROOT.glob("*/SKILL.md")):
            try:
                s = _front(p.read_text(encoding="utf-8"))
                name = s.get("name") or p.parent.name
                found[name] = {**s, "name": name, "dir": str(p.parent)}
            except OSError:
                log.exception("cannot read %s", p)
        _skills = found
        return found


def all_skills() -> dict[str, dict]:
    return _skills if _skills is not None else load()


def enabled(name: str) -> bool:
    s = all_skills()
    return not s or name in s  # no skills folder at all: everything on (tests, old checkouts)


def template(name: str, default: str) -> str:
    """The skill's template text (metadata.template), or the default when the file is missing."""
    s = all_skills().get(name) or {}
    rel = (s.get("metadata") or {}).get("template")
    if rel:
        p = Path(s["dir"]) / rel
        if p.is_file() and ROOT in p.resolve().parents:
            return p.read_text(encoding="utf-8")
    return default


def _public(s: dict) -> dict:
    return {"name": s["name"], "description": s.get("description", ""), "metadata": s.get("metadata", {}),
            "body": s.get("body", "")}


@router.get("/skills")
def list_skills() -> dict:
    from . import proactive
    return {"skills": [{**_public(s), "builder": s["name"] in proactive.BUILDERS} for s in all_skills().values()]}


@router.post("/skills/reload")
def reload_skills() -> dict:
    n = load()
    if not n and ROOT.exists():
        raise HTTPException(500, f"no SKILL.md found under {ROOT}")
    return {"ok": True, "skills": sorted(n)}
