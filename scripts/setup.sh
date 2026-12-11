#!/usr/bin/env bash
# One-command setup for a teammate's Mac. Checks tools, installs dependencies, says what is missing and how to get it.
#   ./scripts/setup.sh frontend   web app only (npm). For people on the UI: see TEAM.md "Frontend without models".
#   ./scripts/setup.sh backend    API (uv) + model scripts + checks the model files
#   ./scripts/setup.sh            everything (= backend + frontend)
# Safe to run again. Installs nothing system-wide by itself: missing tools are printed with the brew line to run.
set -uo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODE="${1:-all}"
ok=0; warn=0
say()  { printf '  %-10s %s\n' "$1" "$2"; }
good() { say "ok" "$1"; }
bad()  { say "MISSING" "$1"; warn=$((warn+1)); }

echo "Papierkram setup ($MODE) in $ROOT"
[ "$(uname -s)/$(uname -m)" = "Darwin/arm64" ] || echo "  note: built and tested on Apple Silicon macOS; other systems may need changes"

echo; echo "1. Tools"
need_tools=(git node npm)
case "$MODE" in backend|all) need_tools+=(uv llama-server ffmpeg pdftoppm) ;; esac
missing_brew=()
for t in "${need_tools[@]}"; do
  if command -v "$t" >/dev/null 2>&1; then good "$t ($(command -v "$t"))"
  else
    bad "$t"
    case "$t" in llama-server) missing_brew+=(llama.cpp) ;; pdftoppm) missing_brew+=(poppler) ;; npm) ;; *) missing_brew+=("$t") ;; esac
  fi
done
if command -v node >/dev/null 2>&1; then
  major=$(node -p 'process.versions.node.split(".")[0]')
  [ "$major" -ge 20 ] && good "node $(node -v) (>= 20)" || bad "node >= 20 (have $(node -v)): brew upgrade node"
fi
[ ${#missing_brew[@]} -gt 0 ] && echo "  -> run: brew install ${missing_brew[*]}"

if [ "$MODE" = "frontend" ] || [ "$MODE" = "all" ]; then
  echo; echo "2. Web app (papierkram-web)"
  if command -v npm >/dev/null 2>&1; then
    # organisation rule: never run package install scripts; the build needs none
    (cd "$ROOT/papierkram-web" && npm ci --ignore-scripts --no-audit --no-fund --loglevel=error) && good "npm packages installed" || bad "npm ci failed (see above)"
    if [ ! -f "$ROOT/papierkram-web/.env.local" ]; then
      cat > "$ROOT/papierkram-web/.env.local" <<'ENV'
# Where the web app finds the brain API and the chat model. Defaults: this Mac.
# Frontend without models: point both at the Mac that runs them (see TEAM.md), e.g.
# BRAIN_URL=http://192.168.1.23:8765
# CHAT_BASE_URL=http://192.168.1.23:8080/v1
BRAIN_URL=http://127.0.0.1:8765
CHAT_BASE_URL=http://127.0.0.1:8080/v1
CHAT_MODEL=qwen3.5-4b
ENV
      good "wrote papierkram-web/.env.local (git-ignored)"
    else good "papierkram-web/.env.local exists (kept)"; fi
  fi
fi

if [ "$MODE" = "backend" ] || [ "$MODE" = "all" ]; then
  echo; echo "3. Brain API (papierkram-api)"
  if command -v uv >/dev/null 2>&1; then
    (cd "$ROOT/papierkram-api" && uv sync --quiet) && good "Python 3.12 venv from uv.lock" || bad "uv sync failed (see above)"
  fi

  echo; echo "4. Model files (6.5 GB, not in git)"
  M="$ROOT/models"
  if [ ! -e "$M" ]; then
    bad "models/ link. Copy ~/Models/hackathon from the demo Mac (AirDrop or USB-C SSD), then: ln -s ~/Models/hackathon \"$M\""
  else
    files=(
      "akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf|chat + vision :8080"
      "bench/qwen/mmproj-Qwen3.5-4B-F16.gguf|chat vision projector"
      "akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf|extraction :8081"
      "akte-models/qwen35-2b-mmproj/mmproj-F16.gguf|extraction projector"
      "embeddinggemma-2|embeddings :8090 (folder)"
      "moonshine/download.moonshine.ai/model/small-streaming-de|speech-to-text German :8091"
      "moonshine/download.moonshine.ai/model/medium-streaming-en|speech-to-text English :8091"
      ".venv/bin/python|Python with moonshine-voice for :8091"
    )
    for row in "${files[@]}"; do
      f="${row%%|*}"; what="${row#*|}"
      [ -e "$M/$f" ] && good "$what" || bad "$what: models/$f"
    done
  fi
fi

echo; echo "5. Security self-check (organisation rule: before work and before every commit)"
node "$ROOT/security/selfcheck.mjs" 2>&1 | tail -1

echo
if [ "$warn" -eq 0 ]; then
  echo "Ready."
  case "$MODE" in
    frontend) echo "  Next: cd papierkram-web && npm run dev    (needs a brain API + chat model: TEAM.md)";;
    *)        echo "  Next: ./scripts/up.sh    (loads the 4 models once, starts API :8765 and web :3000)";;
  esac
else
  echo "$warn thing(s) missing: fix the MISSING lines above, then run this again."
fi
