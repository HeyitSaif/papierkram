#!/bin/zsh
# Start the four model servers of the decided stack (11 Dec: stay on Qwen3.5-4B). Each loads its model ONCE and keeps it
# in memory; nothing loads per request. Logs: /tmp/papierkram-<port>.log
#   8080 chat + vision   Qwen3.5-4B Q4_K_M (MTP) + mmproj   papierkram-models/start_llm_chat.sh
#   8081 extraction      Qwen3.5-2B Q4_K_M (MTP) + mmproj   papierkram-models/start_llm_extract.sh
#   8090 embeddings      EmbeddingGemma 2 (text/image/audio) papierkram-models/start_embed.sh
#   8091 speech-to-text  Moonshine de + en (STT_ENGINE=parakeet for Parakeet v3) papierkram-models/start_stt.sh
# Alternatives kept on disk, not started: start_llm_chat_9b.sh, start_llm_chat_qwen4.sh (see MODELS_READY.md).
R="${0:A:h}/../papierkram-models"
typeset -A S=(8080 start_llm_chat.sh 8081 start_llm_extract.sh 8090 start_embed.sh 8091 start_stt.sh)
for p in 8080 8081 8090 8091; do
  if lsof -nP -iTCP:$p -sTCP:LISTEN >/dev/null; then echo "$p already running"; continue; fi
  nohup "$R/${S[$p]}" > /tmp/papierkram-$p.log 2>&1 &
  echo "$p starting (${S[$p]})"
done
