#!/usr/bin/env python3
"""Rehearse a demo story: ask its questions through the real chat agent and write what came back.

    python3 scripts/demo_flows.py expat                 # web on :3000 (whatever brain :8765 serves)
    python3 scripts/demo_flows.py lawyer --web 3001     # another web port
    python3 scripts/demo_flows.py all --web 3001 --brain-port 8766   # one after another, restarting the test API per story

Each answer is printed with the tools the agent used, the time, and the expected facts that were found or missed.
The result also goes to notes/demo-flows-2026-12-11/<story>.md. Test data only (demo-data*/ folders).
"""
import argparse, json, pathlib, subprocess, sys, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
OUT = ROOT / "notes" / "demo-flows-2026-12-11"

# story -> [(question, [facts the answer must contain, case-insensitive; "a|b" = either])]
FLOWS = {
    "expat": [
        ("What have you prepared for me?", ["63,08|63.08", "Krankenkasse", "12.01|12 Jan|January 12"]),
        ("What do I have to do before Christmas?", ["63,08|63.08", "15.12|15 Dec|Dec 15|December 15"]),
        ("Did I pay the Rundfunkbeitrag?", ["no|not", "63,08|63.08"]),
        ("What do I need for my Blue Card appointment, and what's missing?", ["photo", "passport"]),
        ("What should I do about the Krankenkasse letter?", ["payslip|Gehaltsabrechnung", "photo|Passfoto"]),
        ("Why is my net salary lower than my colleague's?", ["church|Kirchensteuer", "114,44|114.44"]),
        ("Was heißt Säumniszuschlag?", ["8,00|8.00|8 €|8 Euro"]),
    ],
    "household": [
        ("What have you prepared for me?", ["€|EUR|Euro"]),
        ("What do I have to pay in the next two weeks?", ["44,99|44.99", "133,40|133.40", "386,75|386.75"]),
        ("Is anything overdue?", ["Stadtwerke|no|nothing|nichts"]),
        ("Which invoices are already paid?", ["77812|bookshop|Buchhandlung"]),
        ("What is on my sticky note?", ["23.12|23 Dec", "Ramipril", "386,75|386.75"]),
        ("Show me everything about the heating repair", ["Meyer", "386,75|386.75"]),
    ],
    "patient": [
        ("Summarise the discharge letter for Max Mustermann", ["Ramipril"]),
        ("Which medication was changed?", ["Ramipril", "5 mg|5mg"]),
        ("What does the health insurer need, and by when?", ["22.12|22 Dec|December 22"]),
        ("Why was he referred to cardiology?", ["kardio|cardio"]),
        ("What did the GP dictate?", ["Mustermann|Ramipril|Blutdruck|blood pressure"]),
        ("What have you prepared for me?", []),
    ],
    "lawyer": [
        ("When must we answer the court in 12 O 345/26?", ["23.12|23 Dec|December 23", "03.02|3 Feb|February 3"]),
        ("Everything about Baufix", ["Schneider", "Baufix"]),
        ("What did Mr Schneider say about paying?", ["roof|Dach", "6.900|6,900|6900"]),
        ("Who is the witness for the water damage?", ["Albers"]),
        ("Which contracts can we cancel, and by when?", ["28.02|28 Feb|February 28"]),
        ("What did the team meeting decide?", []),
    ],
}


def ask(q: str, port: int) -> dict:
    body = json.dumps({"messages": [{"id": "1", "role": "user", "parts": [{"type": "text", "text": q}]}]}).encode()
    t0 = time.time()
    first = None
    tools, text = [], []
    req = urllib.request.Request(f"http://127.0.0.1:{port}/api/chat", body, {"content-type": "application/json"})
    for line in urllib.request.urlopen(req, timeout=240):
        line = line.decode().strip()
        if not line.startswith("data: ") or line == "data: [DONE]":
            continue
        e = json.loads(line[6:])
        if e.get("type") == "tool-input-available":
            tools.append(f"{e['toolName']}({json.dumps(e.get('input'), ensure_ascii=False)[:80]})")
        if e.get("type") == "text-delta":
            first = first or time.time() - t0
            text.append(e["delta"])
    return {"q": q, "s": round(time.time() - t0, 1), "first": round(first or 0, 1), "tools": tools, "a": "".join(text).strip()}


def check(answer: str, facts: list[str]) -> tuple[list[str], list[str]]:
    low = answer.lower()
    hit = [f for f in facts if any(p.lower() in low for p in f.split("|"))]
    return hit, [f for f in facts if f not in hit]


def run(story: str, port: int) -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    lines = [f"# Demo flow check: {story}", "", f"Asked through the chat agent on :{port}, {time.strftime('%d.%m.%Y %H:%M')}. Test data only.", ""]
    bad = 0
    for q, facts in FLOWS[story]:
        r = ask(q, port)
        hit, miss = check(r["a"], facts)
        bad += bool(miss)
        mark = "PASS" if not miss else "CHECK"
        print(f"\n[{mark}] {q}  ({r['s']} s, first words {r['first']} s)\n  tools: {', '.join(r['tools']) or 'none'}\n  {r['a'][:600]}" + (f"\n  missing: {miss}" if miss else ""))
        lines += [f"## {mark}: {q}", "", f"- time: {r['s']} s (first words after {r['first']} s)", f"- tools: {', '.join(r['tools']) or 'none'}",
                  f"- expected: {', '.join(facts) or '(free answer)'}" + (f"; missing: {', '.join(miss)}" if miss else ""), "", "> " + r["a"].replace("\n", "\n> "), ""]
    (OUT / f"{story}.md").write_text("\n".join(lines))
    print(f"\n{story}: {len(FLOWS[story]) - bad}/{len(FLOWS[story])} pass -> {OUT / (story + '.md')}")
    return bad


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("story", choices=[*FLOWS, "all"])
    ap.add_argument("--web", type=int, default=3000, help="web port whose /api/chat to use")
    ap.add_argument("--brain-port", type=int, help="with 'all': restart this test API port on each story's brain")
    a = ap.parse_args()
    stories = list(FLOWS) if a.story == "all" else [a.story]
    bad = 0
    for s in stories:
        if a.brain_port:
            subprocess.run(["bash", "-c", f"kill $(lsof -tiTCP:{a.brain_port} -sTCP:LISTEN) 2>/dev/null; sleep 1.5"])
            subprocess.Popen(f"cd '{ROOT}/papierkram-api' && PAPIERKRAM_BRAIN='{ROOT}/data/brains/{s}' exec uv run uvicorn papierkram.api:app "
                             f"--host 127.0.0.1 --port {a.brain_port} > /tmp/papierkram-flows-{s}.log 2>&1", shell=True)
            for _ in range(80):
                try:
                    urllib.request.urlopen(f"http://127.0.0.1:{a.brain_port}/health", timeout=1)
                    break
                except Exception:
                    time.sleep(0.5)
            time.sleep(3)  # startup rebuilds links and cards
        bad += run(s, a.web)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
