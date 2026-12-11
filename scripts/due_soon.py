"""Due-soon check: what is overdue or due in the next days, with short advice from the local chat model.

Meant to run on a schedule (cron or launchd, see Papierkram/plan/DEMO_PLUS.md), fully offline:
  python3 scripts/due_soon.py                 # report for today, next 14 days
  python3 scripts/due_soon.py --today 2026-12-11 --days 7 --notify
  python3 scripts/due_soon.py --no-llm        # list only, no model call
Writes the report to data/reports/due-soon-<date>.md and prints it. Uses only the standard library.
Env: API (default http://127.0.0.1:8765), CHAT (default http://127.0.0.1:8080).
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import subprocess
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
API = os.environ.get("API", "http://127.0.0.1:8765")
CHAT = os.environ.get("CHAT", "http://127.0.0.1:8080")


def get(url: str, timeout: float = 30) -> dict:
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.load(r)


def facts(item_id: str) -> dict:
    """Money and sender from the file's 20 stored fields, when the API has them."""
    try:
        it = get(f"{API}/items/{item_id}")
    except Exception:
        return {}
    v = it.get("verticals") or {}
    money = v.get("money") or v.get("amounts") or []
    if isinstance(money, list):
        money = ", ".join(str(m.get("amount", m) if isinstance(m, dict) else m) for m in money[:3])
    return {"sender": v.get("sender") or v.get("from") or "", "money": money or "",
            "category": it.get("category", ""), "actions": v.get("actions") or []}


def advice(lines: list[str], today: str) -> str:
    prompt = ("Today is " + today + ". These are my open deadlines from my own files:\n" + "\n".join(lines) +
              "\n\nGive me short advice in at most 6 bullet points: what to do first, what is overdue, which "
              "payments to make, anything that looks wrong (duplicates, already paid, a fee). Name the file for "
              "each point. Answer in the language of the files.")
    body = {"messages": [{"role": "user", "content": prompt}], "max_tokens": 400, "temperature": 0.2}
    req = urllib.request.Request(CHAT + "/v1/chat/completions", json.dumps(body).encode(),
                                 {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--today", default=dt.date.today().isoformat())
    ap.add_argument("--days", type=int, default=14)
    ap.add_argument("--overdue-days", type=int, default=60, help="how far back to look for missed deadlines")
    ap.add_argument("--no-llm", action="store_true")
    ap.add_argument("--notify", action="store_true", help="macOS notification with the count")
    a = ap.parse_args()

    today = dt.date.fromisoformat(a.today)
    start = (today - dt.timedelta(days=a.overdue_days)).isoformat()
    end = (today + dt.timedelta(days=a.days)).isoformat()
    events = get(f"{API}/deadlines?from={start}&to={end}")["events"]

    groups: dict[str, list[str]] = {"Overdue": [], "Today": [], "Next 7 days": [], f"Within {a.days} days": []}
    plain = []
    for e in events:
        due = dt.date.fromisoformat(e["date"][:10])
        f = facts(e["id"])
        name = e["item"].get("name") or e["item"].get("title")
        extra = " · ".join(x for x in [f.get("sender", ""), str(f.get("money", ""))] if x)
        line = f"{e['date'][:10]}  {e['label']}  ({name}{' · ' + extra if extra else ''})"
        key = ("Overdue" if due < today else "Today" if due == today else
               "Next 7 days" if due <= today + dt.timedelta(days=7) else f"Within {a.days} days")
        groups[key].append(line)
        plain.append(f"- [{key}] {line}")

    out = [f"# Due soon: {today.isoformat()} (next {a.days} days)", ""]
    for k, rows in groups.items():
        out.append(f"## {k} ({len(rows)})")
        out += [f"- {r}" for r in rows] or ["- nothing"]
        out.append("")
    if plain and not a.no_llm:
        try:
            out += ["## Advice from the local model", "", advice(plain, today.isoformat()), ""]
        except Exception as ex:  # model down: the list is still useful
            out += [f"_No advice: chat model not reachable ({ex.__class__.__name__})._", ""]
    report = "\n".join(out)

    rep_dir = ROOT / "data" / "reports"
    rep_dir.mkdir(parents=True, exist_ok=True)
    path = rep_dir / f"due-soon-{today.isoformat()}.md"
    path.write_text(report)
    print(report)
    print(f"(saved to {path})")
    if a.notify:
        n_over, n_week = len(groups["Overdue"]), len(groups["Today"]) + len(groups["Next 7 days"])
        msg = f"{n_over} overdue, {n_week} due this week"
        subprocess.run(["osascript", "-e", f'display notification "{msg}" with title "Papierkram" '
                        f'subtitle "Due-soon check"'], check=False)


if __name__ == "__main__":
    main()
