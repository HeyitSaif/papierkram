#!/bin/zsh
# Run a single chat server experiment on spare port 8083 (expects web copy on 3001).
# Usage: run_chat_exp.sh <config_name> <runs> <extra llama-server args...>
set -u
NAME="$1"
RUNS="$2"
shift 2

DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
LOG="$DIR/srv_${NAME}.log"
PORT=8083
WEB_URL="http://127.0.0.1:3001/api/chat"

# Ensure 8083 is free
OLD_PID=$(lsof -tiTCP:$PORT -sTCP:LISTEN 2>/dev/null | head -1)
if [[ -n "$OLD_PID" ]]; then
  echo "ERROR: port $PORT already in use by pid $OLD_PID" >&2
  exit 1
fi

llama-server \
  -m "$ROOT/models/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf" \
  --mmproj "$ROOT/models/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 \
  "$@" \
  --host 127.0.0.1 --port $PORT > "$LOG" 2>&1 &
SRV_PID=$!

cleanup() {
  if kill -0 $SRV_PID 2>/dev/null; then
    kill $SRV_PID 2>/dev/null
    for _ in {1..30}; do
      kill -0 $SRV_PID 2>/dev/null || break
      sleep 0.2
    done
    kill -9 $SRV_PID 2>/dev/null || true
  fi
}
trap cleanup EXIT

# Wait for healthy
READY=0
for _ in {1..120}; do
  if curl -s -m 1 http://127.0.0.1:$PORT/health 2>/dev/null | grep -q '"ok"'; then
    READY=1
    break
  fi
  kill -0 $SRV_PID 2>/dev/null || { echo "Server exited early! Tail log:"; tail -n 30 "$LOG"; exit 1; }
  sleep 0.5
done
if [[ $READY -ne 1 ]]; then
  echo "Server did not become healthy! Tail log:"
  tail -n 30 "$LOG"
  exit 1
fi

# Warmup (same as scripts/up.sh)
curl -s -m 60 http://127.0.0.1:$PORT/v1/chat/completions -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"Sag Hallo."}],"max_tokens":4}' >/dev/null

FP_IDLE=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
echo "=== [$NAME] ready & warm | idle_fp=$FP_IDLE | flags: $* ==="

python3 "$DIR/chat_bench.py" "$NAME" "$WEB_URL" "$RUNS"

FP_AFTER=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
FP_PEAK=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint_peak:/{print $2" "$3; exit}')
MALLOC_HEAP=$(footprint -p $SRV_PID 2>&1 | awk '/MALLOC_LARGE/{s+=$1} END{printf "%.0f MB", s}')
VM_ALLOC=$(footprint -p $SRV_PID 2>&1 | awk '/untagged \(VM_ALLOCATE\)/{print $1" "$2; exit}')
echo "MEMORY [$NAME]: idle=$FP_IDLE | after=$FP_AFTER | peak=$FP_PEAK | malloc_large=$MALLOC_HEAP | gpu_vm=$VM_ALLOC"

# Print compact prompt/eval cache stats from server log
grep -E 'prompt eval time|eval time|drafted|kv buffer size|recurrent|checkpoint|cache_ram' "$LOG" | tail -n 18 || true
