#!/usr/bin/env bash
# Put the brain back to the saved demo state (11 Dec, after the menu/memo fixes). Stops the API, swaps the folder,
# starts the API again. Use before the recording or the live demo instead of re-seeding (re-seeding takes minutes
# and the small model can title files differently each time).
#   ./scripts/restore_demo.sh          restore data/snapshots/demo-ready
#   ./scripts/restore_demo.sh save     save the current brain as the new demo-ready copy
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SNAP="$ROOT/data/snapshots/demo-ready"
stop_api() { local p; p=$(lsof -tiTCP:8765 -sTCP:LISTEN || true); [ -n "$p" ] && kill $p && sleep 1.5 || true; }
start_api() {
  (cd "$ROOT/papierkram-api" && nohup uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8765 > /tmp/papierkram-api.log 2>&1 &)
  for _ in $(seq 1 60); do curl -s -m 1 127.0.0.1:8765/health >/dev/null && { echo "API up"; return; }; sleep 0.5; done
  echo "API did not start, see /tmp/papierkram-api.log"; exit 1
}
stop_api
if [ "${1:-}" = "save" ]; then
  rm -rf "$SNAP"; mkdir -p "$(dirname "$SNAP")"; cp -a "$ROOT/data/brain" "$SNAP"; echo "saved $SNAP"
else
  [ -d "$SNAP" ] || { echo "no snapshot at $SNAP"; exit 1; }
  rm -rf "$ROOT/data/brain"; cp -a "$SNAP" "$ROOT/data/brain"; echo "restored from $SNAP"
fi
start_api
