#!/bin/zsh
# Upload every file in demo-data/ to the running API (POST /ingest). Files are searchable at once; the
# background workers read, file and digest them (watch: curl -N http://127.0.0.1:8765/events).
#   ./scripts/seed_demo.sh            # all of demo-data/
#   ./scripts/seed_demo.sh some/dir   # another folder
set -e
ROOT=${0:A:h:h}
DIR=${1:-$ROOT/demo-data}
API=${API:-http://127.0.0.1:8765}
[[ -d "$DIR" ]] || { echo "No folder $DIR (make one: cd papierkram-api && uv run python ../scripts/make_demo_data.py)"; exit 1; }
curl -s -m 2 "$API/health" > /dev/null || { echo "API not running on $API (./scripts/start_all.sh)"; exit 1; }
for f in "$DIR"/*(.N); do
  printf '%-55s ' "${f:t}"
  curl -s -m 60 -X POST "$API/ingest" -F "files=@$f" \
    | python3 -c 'import json,sys; r=json.load(sys.stdin)[0]; print(r["id"], r["status"], "(duplicate)" if r.get("duplicate") else "")'
done
echo "Queued. Progress: curl -s $API/stats | python3 -m json.tool"
