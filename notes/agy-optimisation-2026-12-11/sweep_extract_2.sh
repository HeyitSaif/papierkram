#!/bin/zsh
set -e
DIR="$(cd "$(dirname "$0")" && pwd)"
R="$DIR/run_extract_exp.sh"

# 1. Control: NO MTP (measure exact MTP speedup on extraction)
"$R" ext_nomtp_1call_c1 one_call 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --cache-ram 512 -ctxcp 4 --swa-full

# 2. MTP 3 + q4_0 KV + swa-full + two_call_par (c=1)
"$R" ext_mtp3_2call_par_c1 two_call_par 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 --cache-ram 512 -ctxcp 4 --swa-full

# 3. MTP 4 + q4_0 KV + swa-full + two_call_par (c=1)
"$R" ext_mtp4_2call_par_c1 two_call_par 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full

# 4. MTP 4 + q4_0 KV + swa-full + one_call (c=1)
"$R" ext_mtp4_1call_c1 one_call 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full

# 5. MTP 4 + --cache-reuse 256 + one_call (c=1)
"$R" ext_mtp4_reuse_1call_c1 one_call 1 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full --cache-reuse 256

# 6. MTP 4 + -np 2 + one_call at conc=2 (matches WORKERS=2)
"$R" ext_mtp4_1call_c2 one_call 2 0 \
  -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full

# 7. MTP 4 + -np 4 + one_call at conc=4 (4 files in parallel!)
"$R" ext_np4_1call_c4 one_call 4 0 \
  -np 4 -kvu --kv-unified-per-slot 6144 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full

# 8. MTP 4 + -np 4 + two_call at conc=4 (existing extract.py, just 4 workers + 4 slots!)
"$R" ext_np4_2call_c4 two_call 4 0 \
  -np 4 -kvu --kv-unified-per-slot 6144 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 --cache-ram 512 -ctxcp 4 --swa-full
