#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_chat_exp.sh"

# Head-to-head 2-run (80-check) validation on idle GPU
"$R" final_base_2r 2 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 \
  --spec-type draft-mtp --spec-draft-n-max 2

"$R" final_q8_mtp3_2r 2 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 --cache-ram 1024 -ctxcp 8 --swa-full

"$R" final_q4_mtp4_2r 2 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 1024 -ctxcp 8 --swa-full
