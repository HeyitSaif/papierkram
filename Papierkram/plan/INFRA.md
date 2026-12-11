# Infrastructure

**Update when:** a process, port, model, start script or memory figure changes.
**Last verified:** 2026-12-11 05:00, M4 Pro 48 GB, macOS 15 (all six processes running, numbers below measured).

## Principle

**Every model is loaded once, at start-up, and stays in memory.** Nothing loads a model per request or per file. One command brings the whole stack up, warms every model with a throwaway request, and prints what is running and how much memory it uses. Everything listens on `127.0.0.1` only; nothing talks to the internet.

## The stack (decided 11 Dec: stay on Qwen3.5-4B)

| Port | Process | Model (loaded once) | Start script | RAM | Speed |
|---|---|---|---|---|---|
| 8080 | llama-server: **chat, tools, vision** | Qwen3.5-4B Q4_K_M with MTP draft heads (draft 4) + mmproj F16, 2 slots sharing 24k, q4 KV, prompt cache capped at 1 GB, thinking off | `papierkram-models/start_llm_chat.sh` | 1.5–2.4 GB | 74–109 tok/s; median answer 6.6 s; reads a letter scan in 3.6 s |
| 8081 | llama-server: **extraction** (20 verticals) | Qwen3.5-2B Q4_K_M with MTP (draft 3), text only (no mmproj), 2 slots sharing 16k, q4 KV | `papierkram-models/start_llm_extract.sh` | 0.5–0.9 GB | 20 fields in 3–7 s (two calls at once) |
| 8090 | llama-server: **embeddings** | EmbeddingGemma 2 UD-Q4_K_XL + mmproj Q8 (text, image, audio in one 768-d space) | `papierkram-models/start_embed.sh` | 0.7–0.9 GB | text ~5 ms each in batches of 64; image 0.6 s (was 1.6 s) |
| 8091 | Python: **speech-to-text** | Moonshine small-streaming-de + medium-streaming-en, both held in memory (`STT_ENGINE=parakeet` → Parakeet TDT 0.6B v3, DE+EN in one model, ~2.4 GB) | `papierkram-models/start_stt.sh` → `stt_server.py` | 0.9 GB | load 1.2 s once; 0.6 s for a 6 s clip, 1.4 s for a 20 s meeting clip |
| 8765 | FastAPI: **brain API** | none (calls the four above); SQLite FTS5 + numpy vectors in memory | `scripts/start_all.sh` | 0.1 GB | search 13–125 ms |
| 3000 | Next.js: **web** (assistant-ui chat + canvas) | none (chat route streams from :8080) | `scripts/start_all.sh` | 0.1 GB | — |

**Total ≈ 3.5–4.5 GB** for the four models since the 11 Dec 15:00 flag change (was 13.9 GB: the chat server's default 8 GB prompt cache grew without bound). Measured flags and trade-offs: [`../../notes/agy-optimisation-2026-12-11/REPORT.md`](../../notes/agy-optimisation-2026-12-11/REPORT.md). Before the change, with everything up, ~11 GB of memory stays free on the 48 GB Mac. Weights live in `~/Models/hackathon` (≈30 GB, reached through the `models/` symlink), are memory-mapped by llama-server and stay resident once warmed.

Kept on disk, **not** started (see `papierkram-models/MODELS_READY.md`): Qwen3.5-9B (`start_llm_chat_9b.sh`, smarter, 33 tok/s), Ora Qwen4-35B-A3B (`start_llm_chat_qwen4.sh`; pushed the Mac into swap next to the other servers).

## Commands

```bash
./scripts/up.sh            # load every model once, warm it, start API + web, print the status table
./scripts/up.sh status     # status table only (port, role, model, RAM, free memory)
./scripts/share.sh         # same models + API, then one ngrok tunnel to :8765 for teammates (API_GUIDE.md)
./scripts/down.sh          # stop web, API and all four model servers
./scripts/seed_demo.sh     # ingest demo-data/
./scripts/reset_brain.sh   # empty data/brain (asks for "yes")
```

`up.sh` does, in order:
1. `start_models.sh`: start 8080, 8081, 8090, 8091 if not already listening (logs `/tmp/papierkram-<port>.log`).
2. Wait for each `/health` (up to 2 min each).
3. Warm-up: one 4-token chat completion on 8080 and 8081, one embedding on 8090; 8091 loads its models at start.
4. `start_all.sh`: API on 8765 (`uv run uvicorn papierkram.api:app`), web on 3000 (`next build` + `next start`).
5. Print the status table.

It reuses anything already running, so running it twice is safe.

## Request flow

```
browser :3000 ──/api/chat──► Next route ──streamText──► :8080 Qwen3.5-4B (tool calls)
        │                         └─ tools ──/api/brain/*──► :8765 brain API
        └──/api/brain/* (proxy, same origin)──────────────► :8765 brain API
:8765 upload ──────── image/scan → Tesseract (CPU, ~0.2 s) → searchable by its words at once
:8765 ingest worker ─┬─ image/scan → :8080 vision (read the page to text); scan pages 2+ → Tesseract
                     ├─ text → :8081 extraction (20 verticals, JSON schema)
                     ├─ audio → :8091 speech-to-text (models already in memory)
                     └─ all → :8090 embeddings (batches of 64) → SQLite + numpy
```

## Rules

- Never start a second copy of a model: `start_models.sh` skips a port that is already listening.
- Change a model only by editing its start script in `papierkram-models/` and noting it in `Papierkram/BRAIN.md` (decisions log) and this page.
- No downloads, benchmarks or other heavy GPU jobs on the demo Mac after 16:00.
- Run `./scripts/up.sh` at least 10 minutes before the demo, then one throwaway query in the browser.
- Wi-Fi off test at 15:30: the fonts are built into the app (next/font), and no process calls out.

## If something is down

| Symptom | Check | Fix |
|---|---|---|
| A port shows DOWN in the status table | `tail /tmp/papierkram-<port>.log` | `./scripts/down.sh && ./scripts/up.sh` |
| Chat answers but files never become ready | API log `/tmp/papierkram-api.log`; `curl 127.0.0.1:8765/stats` (queue) | restart the API only: kill 8765, `./scripts/start_all.sh` |
| Memory pressure / swap | `./scripts/up.sh status` (free memory) | close other apps; never run the Qwen4 script next to the others |
| Speech server down | API falls back to the one-shot Moonshine runner (slower, 0.5–1.5 s extra per file) | `./scripts/start_models.sh` restarts only what is missing |
