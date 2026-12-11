#!/bin/zsh
# Balanced chat model: Qwen3.5-9B Q4_K_M + vision, 2 slots x 16k, q8 KV. Port 8080 (stop start_llm_chat.sh first).
# Measured on M4 Pro 48 GB: 33 tok/s (31 at 7k context) without MTP, ~7 GB, letter photo 7/7, tools + JSON pass, GPQA 81%.
# Uses the MTP build (faster) automatically once its download has finished (akte-models/qwen35-9b-mtp/*.done).
H="${0:A:h}/../models"; MTPF="$H/akte-models/qwen35-9b-mtp/Qwen3.5-9B-Q4_K_M.gguf"
if [[ -f "$MTPF.done" ]]; then MODEL=$MTPF; SPEC=(--spec-type draft-mtp --spec-draft-n-max 2); else MODEL="$H/bench/qwen/Qwen3.5-9B-Q4_K_M.gguf"; SPEC=(); fi
exec llama-server -m "$MODEL" --mmproj "$H/akte-models/qwen35-9b-mmproj/mmproj-F16.gguf" \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' \
  -fa on -ngl 99 -np 2 --kv-unified-per-slot 16384 -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 $SPEC \
  --host 127.0.0.1 --port ${PORT:-8080}
