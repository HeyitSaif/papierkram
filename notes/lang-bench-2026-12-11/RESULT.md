# Backend language: Python vs Go vs Node vs Bun (11 Dec 2026)

**Decision:**
- Keep the stack as it is: models in llama.cpp `llama-server` (C++), the brain API in Python (FastAPI + numpy + SQLite), and the web app and chat agent in Node (Next.js + AI SDK).
- No rewrite. The language of the API decides almost nothing: the API is 56 MB of a 13.9 GB stack, and it answers in 2–46 ms against 6–11 s for the model.
- The memory to win is in the model servers' flags. See `../agy-optimisation-2026-12-11/REPORT.md` and the `--cache-ram` lines below.

## What we measured

Machine: M4 Pro, 48 GB. Each test was a small HTTP server with the API's hot path:
- an FTS5 query on a copy of the demo brain;
- a dense top-10 over **50,000 × 768 float32 vectors** (154 MB, about a 5,000-file brain with chunks);
- JSON out.

Load came from `ab` (300 requests at 1 connection, 1,000 at 8), without keep-alive, because `ab -k` hangs on Bun. Raw lines are in `results.txt`; servers are `py_server.py`, `go_server.go` and `js_server.mjs`.

| | Python 3.12: FastAPI + numpy | Go 1.27: stdlib | Node 22: node:http + node:sqlite | Bun 1.4: same JS |
|---|---|---|---|---|
| Memory, idle server | 74 MB | **7 MB** (RSS) | 20 MB | 11 MB |
| Memory, 50k vectors loaded | 228 MB | 299 MB | 170 MB | **161 MB** |
| Search, 1 user: median / p95 | **2 ms / 3 ms** | 32 / 59 ms | 31 / 45 ms | 355 / 588 ms ¹ |
| Search, 8 at once: req/s | **1,059** | 159 | 31 ² | 3 ¹ |
| Empty `/health`, 8 at once: req/s | 3,026 | **36,354** | 36,321 | 6,575 ¹ |
| SQLite with FTS5 | built in | **not in stdlib** (cgo or modernc) | built in (`node:sqlite`) | built in (`bun:sqlite`) |

Notes:
1. **Bun** answered through its `node:http` compatibility layer, and `ab` speaks HTTP/1.0. That number says more about this pairing than about Bun. It is not tuned and not trusted.
2. **Node** runs JavaScript on one thread, so a 30 ms vector loop blocks every other request.

Other measurement notes:
- **Go and Node used a plain loop.** Python's `M @ Q` goes through Apple's Accelerate BLAS, so it uses the matrix units.
- **Go could close the gap** with gonum plus a BLAS through cgo. That is the library point: Python gets it for free, Node has no maintained BLAS binding, and Go needs cgo.
- **`footprint` misreads Go.** It reports about 4.4 GB for the idle Go server while RSS is 7 MB; the Go runtime's address-space reservation shows up as footprint. We used RSS for Go.

## Libraries the brain API leans on (not measured: from the code)

| Need | Python (now) | Go | Node |
|---|---|---|---|
| Vectors | numpy (BLAS) | gonum, cgo | none fast |
| PDF text and rendering | PyMuPDF, poppler | cgo bindings only | pdf.js (slow), poppler via shell |
| Speech-to-text | moonshine-voice, Parakeet (onnx) | none | onnxruntime-node |
| OCR | tesseract via CLI | same CLI | same CLI |
| Talking to models | plain HTTP to llama-server | same | same, plus AI SDK (used by the chat agent) |

## The live stack (footprint, 11 Dec 13:00)

| Process | Memory |
|---|---|
| Chat model (:8080) | 9.9 GB |
| Extraction model (:8081) | 2.2 GB |
| Embeddings (:8090) | 0.8 GB |
| Speech-to-text (:8091) | 0.6 GB |
| **Brain API (:8765)** | **56 MB** |
| Web (:3000) | 92 MB |

Live API timing:
- one search: 2–46 ms;
- `/context` for 3 files: 2 ms;
- one query embedding: 15 ms.

## Where the memory is: the chat server's prompt cache

llama-server keeps up to `--cache-ram` 8192 MiB of saved prompt states by default. For the hybrid Qwen3.5 that is most of the 9.9 GB. Tested on a copy on :8083 with the demo questions (`scripts/model_bench.py`):

| Flags | Memory after 12 questions | Checks | Time to first tool on the long questions |
|---|---|---|---|
| default (8 GB cache, 32 checkpoints) | 9.9 GB | 80/80 | 4–5 s |
| `--cache-ram 1024` | 3.3 GB | 77/80 ³ | 6–10 s |
| `--cache-ram 512 -ctxcp 8` | 2.7 GB | 79/80 | 7–9 s |

3. The 1024 run took place while the live server was also busy.

Smaller cache means about 7 GB less, at the price of 3–4 s slower answers on long questions: the model re-reads the prompt when no saved state fits. agy (Gemini 4 Neon High) is sweeping 2048/4096 and the other flags. Its result decides the final line in `papierkram-models/start_llm_chat.sh`.

## Model serving: why llama-server stays (not measured: from what we know)

**llama-server, one process per model** (what we run):
- it keeps every model warm and gives full control of flags: MTP drafts, q8 KV, cache, vision projector;
- the same binary runs on AMD through Vulkan or ROCm, and AMD's Lemonade server builds on llama.cpp. That is the AMD story for the pitch.

**Rejected alternatives:**
- **llama-swap or a router mode** that loads models on demand saves memory when idle. It adds seconds when a model swaps in, which is bad in a live demo.
- **Ollama** wraps llama.cpp with fewer flags. MTP drafts, `--kv-unified-per-slot` and the cache controls are not all reachable there.
- **MLX** is fast on Apple chips but runs on Apple only, which breaks the AMD story.
