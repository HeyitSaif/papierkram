#!/bin/zsh
# Akte chat + tools + vision: Qwen3.5-4B Q4_K_M with MTP heads (draft 2), 2 slots x 16k, q8 KV. Port 8080.
# Measured on M4 Pro 48 GB: 51 tok/s prose, 65 tok/s tool calls, 4.6-4.9 GB RAM.
H="${0:A:h}/../models"
exec llama-server -m "$H/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf" \
  --mmproj "$H/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 \
  --spec-type draft-mtp --spec-draft-n-max 2 \
  --host 127.0.0.1 --port 8080
