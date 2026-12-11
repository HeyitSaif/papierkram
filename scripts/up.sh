#!/bin/zsh
# ONE command for the whole stack: load every model once, warm it, then start the API and the web app.
#   ./scripts/up.sh            start (or reuse) everything, then print the status table
#   ./scripts/up.sh status     only print the status table
# Order: models (8080 8081 8090 8091) -> wait until healthy -> warm-up request each -> API 8765 -> web 3000.
ROOT=${0:A:h:h}
zmodload zsh/datetime
export NEXT_TELEMETRY_DISABLED=1
ok() { curl -s -m 2 "$1" 2>/dev/null | grep -q '"ok\|ok"\|"status":"ok"\|"ok": true'; }
status() {
  printf "\n%-6s %-16s %-44s %8s\n" PORT ROLE MODEL RAM_GB
  for row in "8080|chat + vision|Qwen3.5-4B Q4_K_M MTP + mmproj F16" "8081|extraction|Qwen3.5-2B Q4_K_M MTP + mmproj" \
             "8090|embeddings|EmbeddingGemma 2 Q4 + mmproj Q8" "8091|speech-to-text|${STT_ENGINE:-moonshine} (loaded once)" \
             "8765|brain API|FastAPI + SQLite + numpy" "3000|web|Next.js + assistant-ui"; do
    p=${row%%|*}; rest=${row#*|}; role=${rest%%|*}; model=${rest#*|}
    pid=$(lsof -tiTCP:$p -sTCP:LISTEN 2>/dev/null | head -1)
    if [[ -n $pid ]]; then rss=$(ps -o rss= -p $pid | awk '{printf "%.2f",$1/1048576}'); else rss="DOWN"; fi
    printf "%-6s %-16s %-44s %8s\n" $p "$role" "$model" $rss
  done
  echo; vm_stat | awk '/Pages free/{f=$3} /Pages inactive/{i=$3} END{printf "free+inactive memory: %.1f GB\n",(f+i)*16384/1073741824}'
}
[[ "$1" == status ]] && { status; exit 0; }

echo "== 1/4 models: load once"
"$ROOT/scripts/start_models.sh"
for p in 8080 8081 8090 8091; do
  for i in {1..240}; do ok http://127.0.0.1:$p/health && break; sleep 0.5; done
  ok http://127.0.0.1:$p/health && echo "$p healthy" || { echo "$p did not come up: see /tmp/papierkram-$p.log"; exit 1; }
done

echo "== 2/4 warm-up (first request is the slow one: do it now, not on stage)"
for p in 8080 8081; do
  t=$EPOCHREALTIME
  curl -s -m 60 http://127.0.0.1:$p/v1/chat/completions -H 'content-type: application/json' \
    -d '{"messages":[{"role":"user","content":"Sag Hallo."}],"max_tokens":4}' >/dev/null && \
    printf "%s warm (%.1f s)\n" $p $(( EPOCHREALTIME - t ))
done
curl -s -m 30 http://127.0.0.1:8090/v1/embeddings -H 'content-type: application/json' \
  -d '{"input":["task: search result | query: Steuerbescheid"]}' >/dev/null && echo "8090 warm"
curl -s -m 5 http://127.0.0.1:8091/health; echo

echo "== 3/4 brain API :8765 + 4/4 web :3000"
"$ROOT/scripts/start_all.sh" || exit 1
# warm the chat agent's prompt prefix (system prompt + 8 tools, ~1,900 tokens) so the first question on stage skips it (agy review)
t=$EPOCHREALTIME
curl -s -m 60 http://127.0.0.1:3000/api/chat -H 'content-type: application/json' \
  -d '{"messages":[{"id":"warm","role":"user","parts":[{"type":"text","text":"What have you prepared for me?"}]}]}' >/dev/null \
  && printf "chat agent warm (%.1f s)\n" $(( EPOCHREALTIME - t ))
status
echo "Open http://127.0.0.1:3000"
