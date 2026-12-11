#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
E="$DIR/run_embed_exp.sh"

# Re-verify embed configs in reverse order to eliminate any transient GPU contention
"$E" emb_v_c2048_b4096_ub1024 1 -c 2048 -b 4096 -ub 1024 -ngl 99
"$E" emb_v_c2048_b2048_ub1024 1 -c 2048 -b 2048 -ub 1024 -ngl 99
"$E" emb_v_c4096_b4096_ub1024 1 -c 4096 -b 4096 -ub 1024 -ngl 99
"$E" emb_v_base_recheck 1 -c 8192 -b 8192 -ub 8192
