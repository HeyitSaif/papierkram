#!/bin/zsh
# Start the Papierkram API (127.0.0.1:8765) and web app (127.0.0.1:3000). Model servers (8080 8081 8090 8091) must already run; ./scripts/up.sh does everything
# (./scripts/start_models.sh). Logs: /tmp/papierkram-api.log, /tmp/papierkram-web.log.
#   WEB_MODE=dev ./scripts/start_all.sh   # next dev instead of build + start
set -e
ROOT=${0:A:h:h}
export NEXT_TELEMETRY_DISABLED=1

echo "== models"
"$ROOT/scripts/check_models.sh" | tee /dev/stderr | grep -q DOWN && { echo "A model server is down: run ./scripts/start_models.sh first."; exit 1; }

up() { curl -s -m 2 -o /dev/null -w '%{http_code}' "$1" 2>/dev/null | grep -q 200; }

echo "== api :8765"
if up http://127.0.0.1:8765/health; then echo "already running"; else
  (cd "$ROOT/papierkram-api" && nohup uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8765 > /tmp/papierkram-api.log 2>&1 &)
  for i in {1..60}; do up http://127.0.0.1:8765/health && break; sleep 0.5; done
  up http://127.0.0.1:8765/health && echo "started" || { echo "API failed, see /tmp/papierkram-api.log"; exit 1; }
fi

echo "== web :3000"
if up http://127.0.0.1:3000/; then echo "already running"; else
  cd "$ROOT/papierkram-web"
  [[ -d node_modules ]] || npm install --ignore-scripts --no-audit --no-fund
  if [[ "${WEB_MODE:-prod}" == "dev" ]]; then
    nohup npm run dev > /tmp/papierkram-web.log 2>&1 &
  else
    npm run build > /tmp/papierkram-web-build.log 2>&1 || { echo "build failed, see /tmp/papierkram-web-build.log"; exit 1; }
    nohup npm run start > /tmp/papierkram-web.log 2>&1 &
  fi
  for i in {1..120}; do up http://127.0.0.1:3000/ && break; sleep 0.5; done
  up http://127.0.0.1:3000/ && echo "started" || { echo "web failed, see /tmp/papierkram-web.log"; exit 1; }
fi
echo "Open http://127.0.0.1:3000"
