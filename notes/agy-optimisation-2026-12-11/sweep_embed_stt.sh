#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
ROOT="$(cd "$DIR/../.." && pwd)"
E="$DIR/run_embed_exp.sh"

"$E" emb_base 1 -c 8192 -b 8192 -ub 8192
"$E" emb_c4096_ub2048 1 -c 4096 -b 4096 -ub 2048
"$E" emb_c2048_ub2048 1 -c 2048 -b 2048 -ub 2048
"$E" emb_c2048_ub1024 1 -c 2048 -b 2048 -ub 1024
"$E" emb_nomm_c2048 0 -c 2048 -b 2048 -ub 2048

echo "=== [STT Moonshine Quick-Win Bench] ==="
"$ROOT/models/.venv/bin/python" -I "$DIR/bench_stt.py"
