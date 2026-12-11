#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_chat_exp.sh"

# MTP draft-n-max sweep + cache-reuse + swa-full
"$R" chat_mtp1 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 1 \
  --cache-ram 1024 -ctxcp 8

"$R" chat_mtp3 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 3 \
  --cache-ram 1024 -ctxcp 8

"$R" chat_mtp4 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 4 \
  --cache-ram 1024 -ctxcp 8

"$R" chat_cache_reuse256 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 3 \
  --cache-ram 1024 -ctxcp 8 --cache-reuse 256

"$R" chat_swa_full 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 3 \
  --cache-ram 1024 -ctxcp 8 --swa-full
