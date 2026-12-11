#!/bin/zsh
# Safety + speed check: test vision_transcribe on recommended chat flags (-ub 512 vs -ub 1024) on spare port 8083.
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
PORT=8083

run_vis() {
  local NAME="$1"; shift
  local LOG="$DIR/vis_${NAME}.log"
  llama-server \
    -m "$ROOT/models/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf" \
    --mmproj "$ROOT/models/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf" \
    --jinja --chat-template-kwargs '{"enable_thinking": false}' \
    -fa on -ngl 99 "$@" --host 127.0.0.1 --port $PORT > "$LOG" 2>&1 &
  local PID=$!
  for _ in {1..120}; do
    curl -s -m 1 http://127.0.0.1:$PORT/health 2>/dev/null | grep -q '"ok"' && break
    sleep 0.3
  done
  "$ROOT/papierkram-api/.venv/bin/python" -c "
import sys, pathlib, time
sys.path.insert(0, '$ROOT/papierkram-api')
from papierkram import media, extract
img = pathlib.Path('$ROOT/demo-data/2026-11-28_brief_finanzamt_erinnerung.png').read_bytes()
jpeg, w, h = media.image_for_model(img)
t0 = time.time()
txt, info = extract.vision_transcribe(jpeg, base='http://127.0.0.1:$PORT')
print(f'VIS [$NAME] ({w}x{h}): s={info[\"s\"]}s gen_tps={info[\"gen_tps\"]} chars={len(txt)} finish={info[\"finish\"]} has_1501={\"15.01.2027\" in txt} has_25={\"25\" in txt}')
"
  local FP=$(footprint -p $PID 2>&1 | awk '/phys_footprint:/{print $2" "$3; exit}')
  local PK=$(footprint -p $PID 2>&1 | awk '/phys_footprint_peak:/{print $2" "$3; exit}')
  echo "VIS_MEM [$NAME]: after=$FP | peak=$PK"
  kill $PID 2>/dev/null || true
  for _ in {1..30}; do kill -0 $PID 2>/dev/null || break; sleep 0.2; done
  kill -9 $PID 2>/dev/null || true
}

run_vis vis_base -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2
run_vis vis_opt_ub512 -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 1024 -ctxcp 8 --swa-full
run_vis vis_opt_ub1024 -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 1024 -ctxcp 8 --swa-full
