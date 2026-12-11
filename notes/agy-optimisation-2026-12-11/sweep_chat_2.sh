#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_chat_exp.sh"

# 1. Smaller compute buffer: -b 2048 -ub 512 (with -np 2, cram 1024, cp 8)
"$R" chat_b2048_ub512 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8

# 2. -np 1 (single slot, 16384 ctx) + -b 2048 -ub 512 + cram 1024 cp 8
"$R" chat_np1_b2048_ub512 1 \
  -np 1 -c 16384 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8

# 3. KV q4_0 vs q8_0 (with -np 2, -b 2048 -ub 512, cram 1024 cp 8)
"$R" chat_kv_q4 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8

# 4. KV f16 vs q8_0 (with -np 2, -b 2048 -ub 512, cram 1024 cp 8)
"$R" chat_kv_f16 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk f16 -ctv f16 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8

# 5. Unified KV (-kvu) + smaller per-slot ctx (12288) + -b 2048 -ub 1024
"$R" chat_kvu_12k_ub1024 1 \
  -np 2 -kvu --kv-unified-per-slot 12288 -ctk q8_0 -ctv q8_0 -b 2048 -ub 1024 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 1024 -ctxcp 8
