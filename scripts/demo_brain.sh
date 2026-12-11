#!/usr/bin/env bash
# One brain per demo story, so a recording never mixes people (Fable review: a mixed brain answers with the wrong
# person's facts). Brains live in data/brains/<story>; the live API on :8765 serves one at a time.
#
#   ./scripts/demo_brain.sh list                 the stories, their files, and which brain :8765 serves now
#   ./scripts/demo_brain.sh build <story|all>    read the story's demo files into data/brains/<story> (temp API on :8771)
#   ./scripts/demo_brain.sh use <story>          restart :8765 on that brain (cards and links rebuilt at start)
#   ./scripts/demo_brain.sh use main             back to data/brain (the original demo-data brain)
#   ./scripts/demo_brain.sh today <YYYY-MM-DD>   rebuild the cards as if today were that date (recording on another day)
#
# Stories (test files only: demo-data/, demo-data-plus/, demo-data-expat/):
#   expat      Tom Mathew, new in Berlin: Blue Card appointment, Rundfunkbeitrag reminder, health insurer letter
#   household  bills and reminders: NetzPlus twice, Stadtwerke Mahnung, Meyer heating invoice + sticky note, to-do
#   patient    Max Mustermann at the GP: discharge letter, lab report, cardiology referral, insurer letter, dictation
#   lawyer     Kanzlei: Schneider ./. Baufix (court order, opposing counsel, 3-page scan, client call, team notes)
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PLUS="$ROOT/demo-data-plus"
files_for() {
  case "$1" in
    expat) ls "$ROOT"/demo-data-expat/* ;;
    household) for p in rechnung_buchhandlung_bezahlt bahnticket_hamburg beitragsrechnung_kfz_versicherung mahnung_stadtwerke \
                        rechnung_netzplus_internet rechnung_heizung_meyer notizzettel_handschrift invoice_lena_park_design \
                        haushalt_todo; do ls "$PLUS"/*"$p"*; done; ls "$PLUS"/scan_rechnung_netzplus_kopie.pdf ;;
    patient) for p in entlassbrief_klinikum laborbefund_mustermann ueberweisung_kardiologie brief_krankenkasse_unterlagen \
                      diktat_hausarzt_mustermann; do ls "$PLUS"/*"$p"*; done ;;
    lawyer) for p in mietvertrag_gewerbe_kanzlei dienstleistungsvertrag_it_support schreiben_gegenanwalt_roth \
                     akte_baufix_scan landgericht_verfuegung mandantengespraech_schneider teamrunde_kanzlei; do ls "$PLUS"/*"$p"*; done ;;
    *) echo "unknown story: $1 (expat, household, patient, lawyer)" >&2; exit 1 ;;
  esac
}
STORIES="expat household patient lawyer"
pid_on() { lsof -tiTCP:"$1" -sTCP:LISTEN 2>/dev/null || true; }
start_api() {  # port brain-dir log
  (cd "$ROOT/papierkram-api" && PAPIERKRAM_BRAIN="$2" nohup uv run uvicorn papierkram.api:app --host 127.0.0.1 --port "$1" > "$3" 2>&1 &)
  for _ in $(seq 1 80); do curl -s -m 1 "127.0.0.1:$1/health" >/dev/null && return 0; sleep 0.5; done
  echo "API on :$1 did not start, see $3" >&2; exit 1
}
stop_port() { local p; p=$(pid_on "$1"); [ -n "$p" ] && kill $p && sleep 1.5 || true; }

build() {
  local s=$1 dir="$ROOT/data/brains/$1" port=8771
  mkdir -p "$dir"
  [ -f "$dir/INDEX.md" ] || printf '| Date | Category | Title | File | Digest | Status |\n|---|---|---|---|---|---|\n' > "$dir/INDEX.md"
  stop_port $port
  start_api $port "$dir" "/tmp/papierkram-brain-$s.log"
  local paths; paths=$(files_for "$s" | python3 -c 'import json,sys; print(json.dumps([l.strip() for l in sys.stdin if l.strip()]))')
  echo "== $s: $(echo "$paths" | python3 -c 'import json,sys; print(len(json.load(sys.stdin)))') files -> $dir"
  curl -s -m 60 "127.0.0.1:$port/ingest/path" -H 'content-type: application/json' -d "{\"paths\": $paths}" \
    | python3 -c 'import json,sys; d=json.load(sys.stdin); print("   queued", len(d.get("items", d.get("results", []))) if isinstance(d, dict) else d)'
  for _ in $(seq 1 600); do
    q=$(curl -s "127.0.0.1:$port/stats" | python3 -c 'import json,sys; d=json.load(sys.stdin); s=d.get("by_status", {}); print(d.get("queue", 0) + sum(v for k, v in s.items() if k not in ("ready", "needs_review", "failed", "error")))' 2>/dev/null || echo 1)
    [ "$q" = "0" ] && break; sleep 2
  done
  curl -s -X POST "127.0.0.1:$port/drafts/rebuild" > /dev/null
  curl -s "127.0.0.1:$port/stats" | python3 -c 'import json,sys; d=json.load(sys.stdin); print("   files:", d.get("files"), d.get("by_status"), d.get("by_category"))'
  curl -s "127.0.0.1:$port/drafts" | python3 -c 'import json,sys; print("   cards:", [c["title"] for c in json.load(sys.stdin)["drafts"]])'
  stop_port $port
}

case "${1:-list}" in
  list)
    now=$(ps -o command= -p "$(pid_on 8765 | head -1)" 2>/dev/null | head -1 || true)
    for s in $STORIES; do
      n=$(files_for "$s" | wc -l | tr -d ' '); b="$ROOT/data/brains/$s"
      printf '%-10s %2s files  %s\n' "$s" "$n" "$([ -d "$b/.index" ] && echo "built" || echo "not built (build $s)")"
    done
    echo "live :8765 brain: $(cat "$ROOT/data/.live_brain" 2>/dev/null || echo main)" ;;
  build)
    [ -n "${2:-}" ] || { echo "build <story|all>"; exit 1; }
    if [ "$2" = all ]; then for s in $STORIES; do build "$s"; done; else build "$2"; fi ;;
  use)
    s=${2:?use <story|main>}
    if [ "$s" = main ]; then dir="$ROOT/data/brain"; else dir="$ROOT/data/brains/$s"; [ -d "$dir/.index" ] || { echo "build it first: $0 build $s"; exit 1; }; fi
    stop_port 8765
    start_api 8765 "$dir" /tmp/papierkram-api.log
    echo "$s" > "$ROOT/data/.live_brain"
    sleep 2
    curl -s 127.0.0.1:8765/drafts | python3 -c 'import json,sys; print("live :8765 now serves", sys.argv[1], "| cards:", [c["title"] for c in json.load(sys.stdin)["drafts"]])' "$s" ;;
  today)
    d=${2:?today YYYY-MM-DD}
    curl -s -X POST "127.0.0.1:8765/drafts/rebuild?today=$d" | python3 -c 'import json,sys; print("cards as of", sys.argv[1], [c["title"] for c in json.load(sys.stdin)["drafts"]])' "$d" ;;
  *) sed -n '2,15p' "$0" ;;
esac
