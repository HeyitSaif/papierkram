"""Chat-model optimisation bench (isolated copy of scripts/model_bench.py).
Writes strictly inside notes/agy-optimisation-2026-12-11/.

Usage:
  python3 notes/agy-optimisation-2026-12-11/chat_bench.py <name> <chat-url> [runs]
"""
import json
import pathlib
import re
import statistics
import sys
import time
import urllib.request

name, url, runs = sys.argv[1], sys.argv[2], int(sys.argv[3]) if len(sys.argv) > 3 else 1
OUT = pathlib.Path(__file__).resolve().parent
OUT.mkdir(parents=True, exist_ok=True)

# Identical cases and regex checks to scripts/model_bench.py
CASES = [
    ("Bring me my food menus", "search_files",
     [r"pho saigon", r"trattoria", r"baan siam"], []),
    ("Compare my menus: which has vegan dishes under 12 euros?", None,
     [r"pho chay", r"11[.,]4", r"marinara", r"gr(ü|ue)nes curry"],
     [r"tom kha", r"massaman", r"pho bo\b", r"diavola", r"banh mi(?! chay)"]),
    ("Was hat Frau Schneider am Telefon gesagt?", "search_files",
     [r"februar", r"15\.? ?januar|15\.01\.", r"elster", r"\b(sie|ich|die|der|und)\b"],
     [r"31\.? ?februar", r"m(ä|ae)rz", r"oster"]),
    ("What does the Finanzamt want from me, and what should I do?", None,
     [r"(15|fifteenth).{0,12}(jan|januar)|(jan\w*|januar)\s+15|2027-01-15", r"\b25\b", r"elster", r"2025"], [r"31\.? ?feb", r"march|märz"]),
    ("What do I have to do this month?", "get_deadlines",
     [r"heating|heizung", r"\b20\b", r"\b31\b"], []),
    ("What's going on with my flat?", "search_files",
     [r"heating|heizung", r"186"], []),
]


def ask(messages):
    req = urllib.request.Request(url, data=json.dumps({"messages": messages}).encode(),
                                 headers={"content-type": "application/json"})
    t0 = time.time()
    parts, text, tools, first_tool, first_text, err = [], "", {}, None, None, None
    with urllib.request.urlopen(req, timeout=300) as r:
        for raw in r:
            l = raw.decode("utf-8", "ignore").strip()
            if not l.startswith("data:") or l.endswith("[DONE]"):
                continue
            e = json.loads(l[5:])
            t = e.get("type", "")
            if t == "start-step":
                parts.append({"type": "step-start"})
            elif t == "tool-input-available":
                p = {"type": "tool-" + e["toolName"], "toolCallId": e["toolCallId"], "state": "input-available", "input": e["input"]}
                tools[e["toolCallId"]] = p
                parts.append(p)
                first_tool = first_tool or (e["toolName"], round(time.time() - t0, 2))
            elif t == "tool-output-available":
                tools[e["toolCallId"]].update(state="output-available", output=e.get("output"))
            elif t in ("tool-output-error", "tool-input-error"):
                if e.get("toolCallId") in tools:
                    tools[e["toolCallId"]].update(state="output-error", errorText=str(e.get("errorText")))
                err = err or f"{t}: {str(e.get('errorText'))[:120]}"
            elif t == "text-delta":
                if first_text is None:
                    first_text = round(time.time() - t0, 2)
                text += e.get("delta", "")
            elif t == "error":
                err = err or str(e.get("errorText", e))[:200]
    if text:
        parts.append({"type": "text", "text": text})
    tool_names = [p["type"][5:] for p in parts if p.get("type", "").startswith("tool-")]
    return {"id": f"a{len(messages)}", "role": "assistant", "parts": parts}, {
        "tools": tool_names, "first_tool": first_tool, "first_text_s": first_text,
        "total_s": round(time.time() - t0, 2), "answer": text.strip(), "error": err}


out = OUT / f"chat_{name}.jsonl"
out.write_text("")
tot_pass = tot_checks = 0
times = []
ft_times = []
for run in range(runs):
    msgs = []
    for i, (q, want_tool, must, must_not) in enumerate(CASES):
        msgs.append({"id": f"u{i}", "role": "user", "parts": [{"type": "text", "text": q}]})
        try:
            amsg, m = ask(msgs)
        except Exception as ex:
            amsg, m = {"id": f"a{i}", "role": "assistant", "parts": []}, {
                "tools": [], "first_tool": None, "first_text_s": None,
                "total_s": None, "answer": "", "error": repr(ex)[:200]}
        msgs.append(amsg)
        low = m["answer"].lower()
        checks = [(f"has {p}", bool(re.search(p, low))) for p in must] + [(f"not {p}", not re.search(p, low)) for p in must_not]
        if want_tool:
            checks.append((f"tool {want_tool}", bool(m["tools"]) and m["tools"][0] == want_tool))
        checks.append(("answered", len(m["answer"]) > 20 and not m["error"]))
        ok = sum(c for _, c in checks)
        tot_pass += ok
        tot_checks += len(checks)
        if m["total_s"] is not None:
            times.append(m["total_s"])
        if m["first_tool"] is not None:
            ft_times.append(m["first_tool"][1])
        row = {"model": name, "run": run + 1, "q": i + 1, "question": q, "score": f"{ok}/{len(checks)}",
               "failed": [n for n, c in checks if not c], **m}
        with out.open("a") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
        ft_s = m["first_tool"][1] if m["first_tool"] else None
        print(f"[{name} r{run+1} q{i+1}] {ok}/{len(checks)} tot={m['total_s']}s ft={ft_s}s ftxt={m['first_text_s']}s tools={m['tools']} failed={row['failed']}"
              f"{' ERR ' + m['error'] if m['error'] else ''}", flush=True)

summary = {
    "model": name, "summary": True, "runs": runs,
    "checks_passed": tot_pass, "checks": tot_checks,
    "pct": round(100 * tot_pass / max(tot_checks, 1), 1),
    "median_s": round(statistics.median(times), 2) if times else None,
    "mean_s": round(statistics.mean(times), 2) if times else None,
    "max_s": round(max(times), 2) if times else None,
    "total_bench_s": round(sum(times), 2) if times else None,
    "avg_first_tool_s": round(statistics.mean(ft_times), 2) if ft_times else None,
}
with out.open("a") as f:
    f.write(json.dumps(summary) + "\n")
print("SUMMARY:", json.dumps(summary), flush=True)
