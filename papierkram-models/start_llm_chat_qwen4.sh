#!/bin/zsh
# Alternative chat model: Ora Qwen4-35B-A3B 2.6 bpw + vision, MTP, thinking off. Port 8080 (stop start_llm_chat.sh first).
# Measured on M4 Pro 48 GB: 50 tok/s prose, 68 tok/s tool calls, 52 tok/s at 7k context; vision 7/7 on the letter test.
# Uses far more RAM than the 4B: 23 GB of weights memory-mapped plus ~3.2 GB process memory; --lazy-mode off keeps Ora's n-gram table in RAM.
H="${0:A:h}/../models"; Q="$H/bench/qwen"
exec llama-server -m "$Q/ora26/Qwen4-35B-A3B-Ora-2.6bpw-00001-of-00002.gguf" \
  --mmproj "$Q/ora-mmproj/mmproj-Qwen4-35B-A3B-BF16.gguf" \
  --jinja --reasoning off -ngl 999 -fa on -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 \
  --spec-type draft-mtp --lazy-mode off \
  --host 127.0.0.1 --port ${PORT:-8080}
