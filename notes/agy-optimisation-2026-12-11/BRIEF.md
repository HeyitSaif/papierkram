# Brief for the optimisation agent (agy, gemini-4-neon-high), 11 Dec 2026

## Context

We are at **LOCAL HACK** (Copernicus Berlin × AMD), a hackathon that runs today. Hacking ends at 17:00 and demos are at 17:15. **We need to win.** The judges care about AI that runs locally on small hardware (AMD's Ryzen AI / Lemonade story), so speed and low memory are part of the pitch.

**Papierkram** is a private, fully offline brain for your paperwork:
- you drop a file in;
- local models read it, extract 20 fields and file it;
- you then ask in a chat, and it finds, explains and connects your files.

Read first, in this order (read-only):
1. `Papierkram/plan/INFRA.md`: processes, ports, flags, measured numbers.
2. `papierkram-models/README.md` and the `papierkram-models/start_*.sh` scripts.
3. `notes/model-bench-2026-12-11/RESULT.md`: the chat-model bench. Qwen3.5-4B was kept and Nanbeige4.3-3B rejected.
4. `papierkram-api/papierkram/extract.py`: ingest extraction, two calls per file.
5. `papierkram-web/app/api/chat/route.ts`: the chat agent and its tools.

**Machine:** Apple M4 Pro, 48 GB unified memory, macOS 15, llama.cpp 1.1.1 (Homebrew, Metal). The weights are in `models/` → `~/Models/hackathon`.

## The live demo stack: DO NOT stop, restart, kill or reconfigure

| Port | What |
|---|---|
| 8080 | Chat |
| 8081 | Extraction |
| 8090 | Embeddings |
| 8091 | Speech-to-text |
| 8765 | Brain API |
| 3000 | Web |

Teammates are using these right now. Do not send writes to the live API either: no uploads and no reingest, because that would change the demo data.

## Measured so far (by the main agent, today)

**Memory per process** (`footprint -p <pid>`, which includes GPU buffers):

| Port | Process | Footprint |
|---|---|---|
| 8080 | chat | **9.9 GB** (heap 7.9 GB; the weights are a separate 2.65 GB mapped file) |
| 8081 | extraction | 2.2 GB |
| 8090 | embeddings | 0.8 GB |
| 8091 | speech-to-text (Python) | 0.6 GB |
| 8765 | brain API (Python) | 56 MB |
| 3000 | web (Next.js) | 92 MB |

**Chat server prompt cache:** 8080 runs with the llama-server default `--cache-ram 8192` and 32 context checkpoints per slot.
- **Cap tests:** a copy with `--cache-ram 512 -ctxcp 8` stayed at 2.7 GB, and a copy with `--cache-ram 1024` stayed at 3.3 GB.
- **Cost of the cap:** later, longer questions took 3–4 s more before the first tool call (7–9 s against 4–5 s). The likely reason: Qwen3.5 is a hybrid (recurrent) model, so it re-reads the whole prompt when no saved state fits.

**Chat quality baseline** (`scripts/model_bench.py`, 6 demo questions × 2 runs): 80/80 checks, median 6.4 s per answer, slowest 11.2 s.

**Raw speed** (llama-bench): Qwen3.5-4B Q4_K_M reads 659 tok/s and writes 64 tok/s; at 4k context, 708 and 61.

**Ingest:** extraction takes 9–21 s per file (two calls to 8081). Embeddings take about 5 ms per text in batches of 64. The brain API answers a search in 2–46 ms, so the API language is not the bottleneck.

## Your tasks, in order of value

### 1. Chat server (8080): lower memory without slower answers

Find the flag set with the best memory/latency trade-off. Candidates:
- `--cache-ram` 2048 / 4096;
- `-ctxcp` / `--ctx-checkpoints`;
- `-b` / `-ub`, which set the compute buffer (now 4096 / 2048);
- `-np 1` against 2;
- KV `q8_0` against `q4_0` against f16;
- `--spec-draft-n-max` 1 / 2 / 3;
- `--cache-reuse`;
- `--swa-full`, or anything else in `llama-server --help` that matters for Qwen3.5 hybrid models.

How to test one config:

```bash
# copy of the chat server on a spare port (same flags as papierkram-models/start_llm_chat.sh, then your change)
llama-server -m models/akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf --mmproj models/bench/qwen/mmproj-Qwen3.5-4B-F16.gguf \
  --jinja --chat-template-kwargs '{"enable_thinking": false}' -fa on -ngl 99 -np 2 --kv-unified-per-slot 16384 \
  -ctk q8_0 -ctv q8_0 -b 4096 -ub 2048 --spec-type draft-mtp --spec-draft-n-max 2 <YOUR FLAGS> --host 127.0.0.1 --port 8083
# a web copy that talks to it
(cd papierkram-web && CHAT_BASE_URL=http://127.0.0.1:8083/v1 NEXT_TELEMETRY_DISABLED=1 npx next start -H 127.0.0.1 -p 3001)
# quality + latency (about 1 minute per run), then memory
python3 scripts/model_bench.py <config-name> http://127.0.0.1:3001/api/chat 1
footprint -p $(lsof -tiTCP:8083 -sTCP:LISTEN)
```

**Quality must stay at about 80/80** (the checks are in `scripts/model_bench.py`). Results go to `notes/model-bench-2026-12-11/<config-name>.jsonl`.

### 2. Ingest speed (8081 extraction): cut the 9–21 s per file

- **Read the code first:** how `extract.py` calls the model.
- **Ideas to test:**
  - one call instead of two;
  - shorter prompts;
  - `-np` slots and parallel files;
  - MTP draft settings;
  - a JSON-schema grammar cost check;
  - `--cache-reuse` for the shared system prompt.
- **Test setup:**
  - run a copy of the extraction server on port 8084;
  - call it directly with the same prompts;
  - use document texts read **read-only** from `data/snapshots/demo-ready/.index/brain.sqlite` (table `files`, column `full_text`).
- **Measure** seconds per file and whether the 20 fields still come out right.

### 3. Quick wins only

Look at 8090 (embeddings) and 8091 (speech-to-text) for memory or latency wins that need no new downloads.

## Rules

- **Ports:** use only spare ports (8083–8089 for models, 3001–3009 for web copies). Stop every process you start before you finish.
- **Downloads:** none. No models, no packages (pip/npm/brew), no git clones.
- **Files:**
  - **do not edit any existing file** in the repo; two people are editing it right now;
  - write only inside `notes/agy-optimisation-2026-12-11/` (your scripts, logs and the report).
- **Git:** no commands that change anything (no commit, push, checkout, stash or reset).
- **Network:** everything stays on `127.0.0.1`.
- **GPU runs:** one at a time. The demo stack shares the GPU.
- **Time:** finish within 60 minutes. Write the report as you go, so partial results survive.

## Deliverable: `notes/agy-optimisation-2026-12-11/REPORT.md`

1. **One table of every experiment:** config / flags, footprint after the bench, median and slowest answer time, checks passed.
2. **The recommended flags** for `start_llm_chat.sh` and `start_llm_extract.sh`, as exact lines, with the measured gain (GB saved, seconds saved) and any cost.
3. **The ingest result:** seconds per file before and after, and what changed.
4. **A ranked list of further optimisations,** with estimated gain and effort, marked "measured" or "estimated".
5. **Two or three sentences for the pitch** about memory and speed, using only measured numbers.

Every number must come from a measurement in this session. Say "not measured" when it wasn't.
