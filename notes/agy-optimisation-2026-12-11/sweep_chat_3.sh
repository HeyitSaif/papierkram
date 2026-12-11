#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_chat_exp.sh"

# MTP draft-n-max sweep on uniform base (-np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --cache-ram 1024 -ctxcp 8)
"$R" chat_combo_mtp1 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 1 --cache-ram 1024 -ctxcp 8

"$R" chat_combo_mtp2 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 2 --cache-ram 1024 -ctxcp 8

"$R" chat_combo_mtp3 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 --cache-ram 1024 -ctxcp 8

"$R" chat_combo_mtp4 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 1024 -ctxcp 8

# Test --cache-reuse 256 and --swa-full on top of combo
"$R" chat_combo_reuse256 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 --cache-ram 1024 -ctxcp 8 --cache-reuse 256

"$R" chat_combo_swafull 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 --cache-ram 1024 -ctxcp 8 --swa-full
