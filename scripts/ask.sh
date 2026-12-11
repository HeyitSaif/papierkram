#!/bin/zsh
# Ask the chat from the terminal, exactly as the browser does, and print the tool calls and the answer.
#   ./scripts/ask.sh "bring me my food menus"
#   ./scripts/ask.sh "Was hat Frau Schneider am Telefon gesagt?"
[[ -n "$1" ]] || { echo 'usage: ./scripts/ask.sh "question"'; exit 1; }
python3 -c 'import json,sys; print(json.dumps({"messages":[{"id":"u1","role":"user","parts":[{"type":"text","text":sys.argv[1]}]}]}))' "$1" \
| curl -s -N -m 180 http://127.0.0.1:3000/api/chat -H 'content-type: application/json' -d @- \
| python3 -c '
import sys, json
txt = ""
for l in sys.stdin:
    l = l.strip()
    if not l.startswith("data:") or l.endswith("[DONE]"): continue
    e = json.loads(l[5:]); t = e.get("type", "")
    if t == "tool-input-available": print("TOOL", e["toolName"], json.dumps(e["input"], ensure_ascii=False)[:300])
    elif t == "tool-output-available":
        o = e.get("output") or {}
        if "mode" in o: print("  ->", o["mode"], [r["title"] for r in o["results"][:5]])
        elif "events" in o: print("  ->", len(o["events"]), "deadlines")
        elif "ok" in o: print("  ->", "drawn" if o["ok"] else "REFUSED, unknown ids " + str(o.get("unknown")))
        elif "title" in o: print("  -> opened", o["title"])
    elif t == "text-delta": txt += e.get("delta", "")
    elif t == "error": print("ERROR", e)
print("ANSWER:", txt.strip())'
