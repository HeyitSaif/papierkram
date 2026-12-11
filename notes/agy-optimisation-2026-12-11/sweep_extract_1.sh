#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_extract_exp.sh"

# 1. Exact baseline (with mmproj, exact start_llm_extract.sh flags), sequential (1 file at a time)
"$R" ext_base_2call_c1 two_call 1 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2

# 2. Exact baseline (with mmproj), concurrency 2 (matching WORKERS=2)
"$R" ext_base_2call_c2 two_call 2 1 \
  -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2

# 3. Drop unused mmproj + slim flags (8k unified KV, ub 512, cram 512, cp 4), two_call c=1
"$R" ext_nomm_2call_c1 two_call 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4

# 4. Slim server + one_call (all 20 fields in 1 json_schema call), c=1
"$R" ext_nomm_1call_c1 one_call 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4

# 5. Slim server + one_call_short (tighter prompt + 1 json_schema call), c=1
"$R" ext_nomm_1call_short_c1 one_call_short 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4

# 6. Slim server + one_call_obj (json_object, no strict json_schema grammar), c=1
"$R" ext_nomm_1call_obj_c1 one_call_obj 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4

# 7. Slim server + two_call_par (card + details in parallel per file), c=1
"$R" ext_nomm_2call_par_c1 two_call_par 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q8_0 -ctv q8_0 -b 2048 -ub 512 --spec-type draft-mtp --spec-draft-n-max 2 \
  --cache-ram 512 -ctxcp 4
