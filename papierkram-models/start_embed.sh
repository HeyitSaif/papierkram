#!/bin/zsh
# EmbeddingGemma 2 (text Q4 + vision Q8) on :8090. Text: POST /v1/embeddings. Images: see scripts/embed_test.py
cd "${0:A:h}/../models/embeddinggemma-2"
exec llama-server -m embeddinggemma-2-UD-Q4_K_XL.gguf --mmproj mmproj-Q8_0.gguf \
  --embeddings --pooling mean -fa on -c 8192 -b 8192 -ub 8192 --host 127.0.0.1 --port 8090
