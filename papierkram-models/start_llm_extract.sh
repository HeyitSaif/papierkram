#!/bin/zsh
# 20-field extractor, text only: Qwen3.5-2B Q4_K_M with MTP heads (draft 3), 2 slots sharing 16k unified, q4 KV. Port 8081.
# No --mmproj: images go to the 4B on :8080 (config.CHAT_URL), this server only ever gets text (saves 637 MB).
# Flags from agy's sweep (notes/agy-optimisation-2026-12-11/REPORT.md, 11 Dec): footprint 2.7 GB -> 0.8 GB, 103/110 checks.
# Bulk folders with PAPIERKRAM_WORKERS=4: use -np 4 --kv-unified-per-slot 6144 --spec-draft-n-max 4 (3.1-3.6 s per file).
# Put the allowed enum values in the system prompt and give every array maxItems (see akte-models/scripts/test_llm.py).
H="${0:A:h}/../models"
exec llama-server -m "$H/akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 -kvu --kv-unified-per-slot 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 3 \
  --cache-ram 512 -ctxcp 4 --swa-full \
  --host 127.0.0.1 --port 8081
