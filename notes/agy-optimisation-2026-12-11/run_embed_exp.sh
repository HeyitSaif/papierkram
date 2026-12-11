#!/bin/zsh
# Benchmark EmbeddingGemma 2 on spare port 8085.
# Usage: run_embed_exp.sh <name> <use_mmproj:0|1> <extra llama-server args...>
set -u
NAME="$1"
USE_MM="$2"
shift 2

DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
LOG="$DIR/emb_srv_${NAME}.log"
PORT=8085

OLD_PID=$(lsof -tiTCP:$PORT -sTCP:LISTEN 2>/dev/null | head -1)
if [[ -n "$OLD_PID" ]]; then
  echo "ERROR: port $PORT already in use by pid $OLD_PID" >&2
  exit 1
fi

MM_ARGS=()
if [[ "$USE_MM" == "1" ]]; then
  MM_ARGS=(--mmproj "$ROOT/models/embeddinggemma-2/mmproj-Q8_0.gguf")
fi

llama-server \
  -m "$ROOT/models/embeddinggemma-2/embeddinggemma-2-UD-Q4_K_XL.gguf" \
  "${MM_ARGS[@]}" \
  --embeddings --pooling mean -fa on \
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

for _ in {1..120}; do
  curl -s -m 1 http://127.0.0.1:$PORT/health 2>/dev/null | grep -q '"ok"' && break
  kill -0 $SRV_PID 2>/dev/null || { echo "Server exited early!"; tail -n 20 "$LOG"; exit 1; }
  sleep 0.3
done

FP_IDLE=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
echo "=== [EMB $NAME] ready | idle_fp=$FP_IDLE | mm=$USE_MM flags: $* ==="
python3 "$DIR/bench_embed.py" "http://127.0.0.1:$PORT" "$USE_MM"
FP_AFTER=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
FP_PEAK=$(footprint -p $SRV_PID 2>&1 | awk '/phys_footprint_peak:/{print $2" "$3; exit}')
VM_ALLOC=$(footprint -p $SRV_PID 2>&1 | awk '/untagged \(VM_ALLOCATE\)/{print $1" "$2; exit}')
echo "MEMORY [EMB $NAME]: idle=$FP_IDLE | after=$FP_AFTER | peak=$FP_PEAK | gpu_vm=$VM_ALLOC"
