#!/bin/zsh
# Akte 20-field extractor (+ vision): Qwen3.5-2B Q4_K_M with MTP heads, 2 slots x 16k. Port 8081.
# Measured: 95 tok/s, one 20-field JSON in 8.5 s (13 s each, two at once, while chat runs), 2.5-2.7 GB RAM.
# Put the allowed enum values in the system prompt and give every array maxItems (see akte-models/scripts/test_llm.py).
H="${0:A:h}/../models"
exec llama-server -m "$H/akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf" \
  --mmproj "$H/akte-models/qwen35-2b-mmproj/mmproj-F16.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 \
  --spec-type draft-mtp --spec-draft-n-max 2 \
  --host 127.0.0.1 --port 8081
