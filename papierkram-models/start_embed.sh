#!/bin/zsh
# EmbeddingGemma 2 (text Q4 + vision Q8) on :8090. Text: POST /v1/embeddings. Images: see scripts/embed_test.py
# -c 4096 -ub 1024 (agy, 11 Dec): image embedding 1.57 s -> 0.59 s, 0.93 -> 0.86 GB, text speed unchanged. embed.py caps texts at 6,000 chars.
cd "${0:A:h}/../models/embeddinggemma-2"
exec llama-server -m embeddinggemma-2-UD-Q4_K_XL.gguf --mmproj mmproj-Q8_0.gguf \
  --embeddings --pooling mean -fa on -ngl 99 -c 4096 -b 4096 -ub 1024 --host 127.0.0.1 --port 8090
