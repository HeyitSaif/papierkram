#!/bin/zsh
# Run extraction server experiment on spare port 8084.
# Usage: run_extract_exp.sh <name> <mode> <concurrency> <include_mmproj:0|1> <extra llama-server args...>
set -u
NAME="$1"
MODE="$2"
CONC="$3"
USE_MMPROJ="$4"
shift 4

DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
LOG="$DIR/ext_srv_${NAME}.log"
PORT=8084

OLD_PID=$(lsof -tiTCP:$PORT -sTCP:LISTEN 2>/dev/null | head -1)
if [[ -n "$OLD_PID" ]]; then
  echo "ERROR: port $PORT already in use by pid $OLD_PID" >&2
  exit 1
fi

MM_ARGS=()
if [[ "$USE_MMPROJ" == "1" ]]; then
  MM_ARGS=(--mmproj "$ROOT/models/akte-models/qwen35-2b-mmproj/mmproj-F16.gguf")
fi

llama-server \
  -m "$ROOT/models/akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf" \
  "${MM_ARGS[@]}" \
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
  echo "Server did not become healthy!"
  tail -n 30 "$LOG"
  exit 1
fi

curl -s -m 60 http://127.0.0.1:$PORT/v1/chat/completions -H 'content-type: application/json' \
  -d '{"messages":[{"role":"user","content":"Sag Hallo."}],"max_tokens":4}' >/dev/null

FP_IDLE=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
echo "=== [EXT $NAME] ready | idle_fp=$FP_IDLE | mode=$MODE conc=$CONC mmproj=$USE_MMPROJ flags: $* ==="

python3 "$DIR/extract_bench.py" "$NAME" "http://127.0.0.1:$PORT" "$MODE" "$CONC"

FP_AFTER=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
FP_PEAK=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint_peak:/{print $2" "$3; exit}')
MALLOC_HEAP=$(footprint -p $SRV_PID 2>&1 | awk '/MALLOC_LARGE/{s+=$1} END{printf "%.0f MB", s}')
VM_ALLOC=$(footprint -p $SRV_PID 2>&1 | awk '/untagged \(VM_ALLOCATE\)/{print $1" "$2; exit}')
echo "MEMORY [EXT $NAME]: idle=$FP_IDLE | after=$FP_AFTER | peak=$FP_PEAK | malloc_large=$MALLOC_HEAP | gpu_vm=$VM_ALLOC"
