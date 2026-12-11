# papierkram-models

The four local model servers. Each loads its model **once** at start and stays in memory. All listen on `127.0.0.1`
only and speak HTTP. The three llama-servers speak the OpenAI API (`/v1/chat/completions`, `/v1/embeddings`).
Owner: Saif (backend). Detail and measured numbers: [`../Papierkram/plan/INFRA.md`](../Papierkram/plan/INFRA.md).

| Port | Script | Model | RAM | Used by |
|---|---|---|---|---|
| 8080 | `start_llm_chat.sh` | Qwen3.5-4B Q4_K_M + MTP draft heads + vision projector; 2 slots × 16k, q8 KV, thinking off | 4.6 GB | chat route (tool calls, answers), reading scans/photos at ingest |
| 8081 | `start_llm_extract.sh` | Qwen3.5-2B Q4_K_M + MTP | 2.3 GB | ingest: the 20 fields per file as JSON |
| 8090 | `start_embed.sh` | EmbeddingGemma 2 (text, image, audio → one 768-d space) | 0.7 GB | ingest + every search query |
| 8091 | `start_stt.sh` → `stt_server.py` | Moonshine small-streaming-de + medium-streaming-en (`STT_ENGINE=parakeet` → Parakeet TDT 0.6B v3) | 0.9 GB | ingest of audio |

Start everything (models, then API and web): `../scripts/up.sh`. Models only: `../scripts/start_models.sh`.
Check them: `../scripts/check_models.sh`. Stop them: `../scripts/stop_models.sh`.

## Model files (not in git)

The scripts read the weights from `../models`, a link to `~/Models/hackathon`. To get them on another Mac, copy them
from the demo Mac (AirDrop or a USB-C SSD; downloading again is slow on the event Wi-Fi), then
`ln -s ~/Models/hackathon ../models`. `../scripts/setup.sh backend` lists anything missing.

## Kept, not started

These were benchmarked and are not part of the running stack:
- `start_llm_chat_9b.sh`: Qwen3.5-9B. Smarter, 33 tok/s.
- `start_llm_chat_qwen4.sh`: Ora Qwen4-35B-A3B. Swaps next to the other servers.
- `start_llm_chat_nanbeige.sh`: Nanbeige4.3-3B. Same quality, about 3.5× slower answers, no vision. See `../notes/model-bench-2026-12-11/RESULT.md`.

## Rules

- **One copy per model.** `start_models.sh` skips a port that is already listening.
- **Changing a model:** edit its script here and log the decision in `../Papierkram/BRAIN.md`.
- **Comparing chat models:** `python3 ../scripts/model_bench.py <name> <chat-url>`. It uses the demo questions and fixed checks.
- **Late-day limit:** no heavy GPU jobs (benchmarks, downloads) on the demo Mac after 16:00.
