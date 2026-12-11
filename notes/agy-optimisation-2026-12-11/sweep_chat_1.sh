#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_chat_exp.sh"

"$R" chat_base_1r 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2

"$R" chat_cram2048_cp8 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 2048 -ctxcp 8

"$R" chat_cram1024_cp8 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8

"$R" chat_cram512_cp4 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4

"$R" chat_cram0_nocacheidle 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 0 -ctxcp 4
