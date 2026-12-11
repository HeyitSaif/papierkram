#!/bin/zsh
# Candidate chat model (bench 11 Dec): Nanbeige4.3-3B, official GGUF, text only (no vision: scans would still need
# Qwen3.5-4B on 8080). Same shape as start_llm_chat.sh: 2 slots x 16k, q8 KV, thinking off, flash attention.
#   start_llm_chat_nanbeige.sh [Q4_K_M|Q6_K|Q8_0] [port]      default Q6_K on 8082
Q=${1:-Q6_K}; PORT=${2:-8082}
H="${0:A:h}/../models"
exec llama-server -m "$H/bench/nanbeige43/Nanbeige4.3-3B-$Q.gguf" --alias "nanbeige4.3-3b-$Q" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 -c 32768 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 \
  --host 127.0.0.1 --port "$PORT"
