#!/bin/zsh
# Chat + tools + vision: Qwen3.5-4B Q4_K_M with MTP heads (draft 4), 2 slots sharing 24k unified, q4 KV. Port 8080.
# Flags from agy's sweep (notes/agy-optimisation-2026-12-11/REPORT.md, 11 Dec): footprint 9.6 GB -> 1.9 GB (peak 2.4),
# median answer 7.2 -> 6.8 s, 80/80 checks. --cache-ram 1024 caps the prompt cache (default 8 GB grew without bound);
# -ctxcp 8 keeps one 6-turn conversation's checkpoints inside it. Safer q8 KV variant: -ctk q8_0 -ctv q8_0 --spec-draft-n-max 3.
H="${0:A:h}/../models"
exec llama-server -m "$H/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf" \
  --mmproj "$H/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 -kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 \
  --spec-type draft-mtp --spec-draft-n-max 4 \
  --cache-ram 1024 -ctxcp 8 --swa-full \
  --host 127.0.0.1 --port 8080
