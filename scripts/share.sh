#!/bin/zsh
# Share the whole stack with teammates through ONE ngrok tunnel (run on Saif's laptop only).
#
#   ./scripts/share.sh            load every model once (chat, extract, embeddings, speech), start the API, open the tunnel
#   ./scripts/share.sh stop       close the tunnel (models and API keep running)
#   NGROK_URL=papierkram.ngrok.app ./scripts/share.sh    use a reserved ngrok domain, so the URL never changes
#   NGROK_BASIC_AUTH=team:some-pass ./scripts/share.sh  optional password on the tunnel
#
# No auth by default: the URL is public while the tunnel is open, so the brain must hold DEMO DATA ONLY.
# Everything goes through port 8765: /v1 (chat model), /models/*, /ocr, /transcribe, /embed, the brain API, /voice/live.
# Guide for the frontend team: Papierkram/plan/API_GUIDE.md
ROOT=${0:A:h:h}
LOG=/tmp/papierkram-ngrok.log
up() { curl -s -m 2 -o /dev/null -w '%{http_code}' "$1" 2>/dev/null | grep -q 200; }

if [[ "$1" == stop ]]; then
  pkill -f "ngrok http 127.0.0.1:8765" && echo "tunnel closed" || echo "no tunnel running"
  exit 0
fi

command -v ngrok >/dev/null || { echo "ngrok missing: brew install ngrok && ngrok config add-authtoken <token>"; exit 1; }
command -v tesseract >/dev/null || echo "warning: tesseract missing, OCR is off (brew install tesseract)"

echo "== 1/4 models: chat :8080, extract :8081, embeddings :8090, speech :8091 (each loaded once)"
"$ROOT/scripts/start_models.sh" >/dev/null
for p in 8080 8081 8090 8091; do
  for i in {1..240}; do up http://127.0.0.1:$p/health && break; sleep 0.5; done
  up http://127.0.0.1:$p/health && echo "  $p up" || { echo "  $p did not come up: see /tmp/papierkram-$p.log"; exit 1; }
done
curl -s -m 60 http://127.0.0.1:8080/v1/chat/completions -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"Hallo"}],"max_tokens":2}' >/dev/null && echo "  chat model warm"

echo "== 2/4 brain API :8765"
if ! up http://127.0.0.1:8765/system; then
  # An API from before the gateway existed has no /system: restart it.
  pid=$(lsof -tiTCP:8765 -sTCP:LISTEN 2>/dev/null); [[ -n $pid ]] && kill $pid && sleep 1
  (cd "$ROOT/papierkram-api" && nohup uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8765 > /tmp/papierkram-api.log 2>&1 &)
  for i in {1..60}; do up http://127.0.0.1:8765/system && break; sleep 0.5; done
fi
up http://127.0.0.1:8765/system && echo "  up" || { echo "  API failed, see /tmp/papierkram-api.log"; exit 1; }

echo "== 3/4 what the brain holds (must be demo data only: anyone with the URL can read it)"
curl -s http://127.0.0.1:8765/stats | python3 -c 'import sys,json; d=json.load(sys.stdin); print("  files:", d["files"], d["by_category"])'

echo "== 4/4 ngrok tunnel"
if ! curl -s -m 1 http://127.0.0.1:4040/api/tunnels | grep -q public_url; then
  args=(http 127.0.0.1:8765 --log stdout --log-format logfmt)
  NGROK_URL=${NGROK_URL-heyitsaif.ngrok.io}   # Saif's reserved domain; NGROK_URL= for a random one
  [[ -n $NGROK_URL ]] && args+=(--url "$NGROK_URL")
  [[ -n $NGROK_BASIC_AUTH ]] && args+=(--basic-auth "$NGROK_BASIC_AUTH")
  nohup ngrok "${args[@]}" > $LOG 2>&1 &
fi
for i in {1..30}; do
  URL=$(curl -s -m 1 http://127.0.0.1:4040/api/tunnels | python3 -c 'import sys,json
try: print(next(t["public_url"] for t in json.load(sys.stdin)["tunnels"] if t["public_url"].startswith("https")))
except Exception: pass')
  [[ -n $URL ]] && break; sleep 0.5
done
[[ -z $URL ]] && { echo "  no tunnel: see $LOG"; exit 1; }

cat <<EOF

  Shared. Send this to the team (Lily, Matteo, Gökhan):

  API base URL   $URL
  Try it         $URL/playground
  All routes     $URL/docs
  Status         $URL/system

  In papierkram-web/.env.local on their laptop:
    BRAIN_URL=$URL
    CHAT_BASE_URL=$URL/v1

  Stop sharing: ./scripts/share.sh stop
EOF
