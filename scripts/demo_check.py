"""Demo regression test: asks the demo questions in ONE conversation, the way the browser does (history with tool
parts), and prints each tool call, timing and answer. Written by the Fable review (11 Dec); read-only.

  python3 scripts/demo_check.py                      # the demo questions below
  python3 scripts/demo_check.py "question 1" "q 2"   # your own conversation
"""
import json
import sys
import time
import urllib.request

URL = "http://127.0.0.1:3000/api/chat"


def ask(messages):
    req = urllib.request.Request(URL, data=json.dumps({"messages": messages}).encode(),
                                 headers={"content-type": "application/json"})
    t0 = time.time()
    parts, text, tools, first_tool_out, err = [], "", {}, None, None
    with urllib.request.urlopen(req, timeout=180) as r:
        for raw in r:
            l = raw.decode("utf-8", "ignore").strip()
            if not l.startswith("data:") or l.endswith("[DONE]"):
                continue
            e = json.loads(l[5:])
            t = e.get("type", "")
            if t == "start-step":
                parts.append({"type": "step-start"})
            elif t == "tool-input-available":
                p = {"type": "tool-" + e["toolName"], "toolCallId": e["toolCallId"], "state": "input-available",
                     "input": e["input"]}
                tools[e["toolCallId"]] = p
                parts.append(p)
                print(f"   [{time.time()-t0:5.1f}s] TOOL {e['toolName']} {json.dumps(e['input'], ensure_ascii=False)[:400]}")
            elif t == "tool-output-available":
                p = tools[e["toolCallId"]]
                p["state"] = "output-available"
                p["output"] = e.get("output")
                o = e.get("output") or {}
                if first_tool_out is None:
                    first_tool_out = time.time() - t0
                if "mode" in o:
                    s = f"{o['mode']} {[r['title'] for r in o['results'][:6]]} hit={[(r.get('hit') or {}).get('start_s') for r in o['results'][:1]]} q={o.get('query')!r}"
                elif "events" in o:
                    s = f"{len(o['events'])} deadlines: " + "; ".join(f"{x['date']} {x['label'][:40]}" for x in o["events"])
                elif "ok" in o:
                    s = ("drawn " + json.dumps(o.get("blocks"), ensure_ascii=False)[:300]) if o["ok"] else "REFUSED unknown ids " + str(o.get("unknown"))
                elif "title" in o:
                    s = "opened " + o["title"]
                else:
                    s = json.dumps(o, ensure_ascii=False)[:200]
                print(f"   [{time.time()-t0:5.1f}s]   -> {s}")
            elif t == "tool-output-error" or t == "tool-input-error":
                print(f"   [{time.time()-t0:5.1f}s]   TOOL ERROR {json.dumps(e, ensure_ascii=False)[:300]}")
                if e.get("toolCallId") in tools:
                    tools[e["toolCallId"]]["state"] = "output-error"
                    tools[e["toolCallId"]]["errorText"] = str(e.get("errorText"))
            elif t == "text-delta":
                text += e.get("delta", "")
            elif t == "error":
                err = e
                print("   ERROR", json.dumps(e, ensure_ascii=False)[:300])
    if text:
        parts.append({"type": "text", "text": text})
    print(f"   [{time.time()-t0:5.1f}s] ANSWER: {text.strip()}")
    return {"id": f"a{len(messages)}", "role": "assistant", "parts": parts}


DEMO = [
    "Bring me my food menus",
    "Compare my menus: which has vegan dishes under 12 euros?",
    "Was hat Frau Schneider am Telefon gesagt?",
    "What does the Finanzamt want from me, and what should I do?",
    "What do I have to do this month?",
]

msgs = []
for i, q in enumerate(sys.argv[1:] or DEMO):
    print(f"\nUSER {i+1}: {q}")
    msgs.append({"id": f"u{i}", "role": "user", "parts": [{"type": "text", "text": q}]})
    msgs.append(ask(msgs))
