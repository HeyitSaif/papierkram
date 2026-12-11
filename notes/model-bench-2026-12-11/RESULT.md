# Chat model bench: Nanbeige4.3-3B vs Qwen3.5-4B (11 Dec 2026, 12:30–13:00)

**Verdict: stay on Qwen3.5-4B Q4_K_M for chat.**
- **Quality:** Nanbeige4.3-3B answers about as well; its few real misses are on the deadline question.
- **Speed:** it is about 30% slower per token and writes 2.5× longer answers, so a demo answer takes **22 s instead of 6 s**.
- **Vision:** it is text only. Scans would still need Qwen on 8080, which means a fifth model in memory.

## Setup

- **Machine:** M4 Pro 48 GB, macOS 15. llama.cpp 1.1.1 (build 12977), Metal, flash attention.
- **Machine load:** the four Papierkram model servers were running but idle during every measurement.
- **Nanbeige build:** official GGUF from `huggingface.co/Nanbeige/Nanbeige4.3-3B-GGUF`, sha256 checked. It ran with the same server shape as our chat model:
  - `papierkram-models/start_llm_chat_nanbeige.sh`, on port 8082;
  - 2 slots × 16k, q8 KV cache;
  - thinking off (`enable_thinking: false`).
- **Qwen settings:** `start_llm_chat.sh` on 8080; same shape, plus MTP draft heads.
- **Quality test:** `scripts/model_bench.py`.
  - The same chat route and tools for both models (a second web copy on :3001 pointed at 8082), temperature 0.2.
  - 6 demo questions, asked twice as one conversation.
  - Each answer is checked for facts that must appear and mistakes that must not.
  - Raw rows are in this folder (`*.jsonl`).

## Speed (llama-bench, tokens per second)

| Model | File | Read prompt (pp512) | Write (tg64) | Read @ 4k ctx | Write @ 4k ctx | Peak RAM (bench) |
|---|---|--:|--:|--:|--:|--:|
| **Qwen3.5-4B Q4_K_M** (current) | 2.63 GiB | **659** | **64.3** | **708** | **60.6** | ~3.2–3.6 GB |
| Nanbeige4.3-3B Q4_K_M | 2.60 GiB | 466 | 46.5 | 347 | 40.3 | 4.46 GB |
| Nanbeige4.3-3B Q6_K | 3.47 GiB | not tested: the download was stopped once Qwen was chosen | | | | |

**Notes:**
- **Looping:** Nanbeige is a "looped" model. It runs its layers more than once per token, so it is slower than its 3B size suggests, and it falls off faster at long context.
- **Qwen's MTP:** in the server, Qwen also uses its MTP draft heads (65 tok/s on tool calls). Nanbeige has a separate DFlash2 draft model that we did not try.

## Quality (demo conversation, 2 runs)

| Model | Checks passed | Median answer time | Slowest | Avg answer length | Avg time to first tool |
|---|--:|--:|--:|--:|--:|
| **Qwen3.5-4B Q4_K_M** | **80/80** | **6.4 s** | 11.2 s | 545 chars | 2.6 s |
| Nanbeige4.3-3B Q4_K_M | 74/80 | 22.1 s | 31.7 s | 1,356 chars | 4.5 s |

**What the 6 Nanbeige misses were:**
- **Menu question (4 of the 6):** not real errors. The vegan list was correct. It then added a line saying that dishes such as Massaman Curry and Pizza Diavola were left out for costing 12 € or more, and the strict check counts naming them as a miss.
- **"What do I have to do this month?" (2 of the 6):** real errors. In both runs it left out the 31 December utility bill, and it mixed in the 15 January tax deadline.

**Fair warning:** the prompts and checks were tuned on Qwen today, which gives Qwen a home advantage. Nanbeige's own advice is temperature 1.0 for tool use, and we ran it at 0.2.

## What would make Nanbeige worth another look

- **Speed:** try its DFlash2 draft model, and a shorter-answer instruction or a lower `maxOutputTokens` limit.
- **Hardware:** a Ryzen AI laptop with Lemonade, if Nanbeige runs faster there than Qwen.
- **Extraction role:** 20 fields from 1 file, as JSON, against Qwen3.5-2B on 8081. Not tested.

## Files

- **Weights:** `~/Models/hackathon/bench/nanbeige43/Nanbeige4.3-3B-Q4_K_M.gguf` (2.8 GB; delete it if the disk gets tight). Q6_K and Q8_0 were not downloaded: Qwen was chosen, and a bigger Nanbeige file can only be slower.
- **Start script:** `papierkram-models/start_llm_chat_nanbeige.sh [Q4_K_M|Q6_K|Q8_0] [port]`.
- **Quality bench:** `python3 scripts/model_bench.py <name> <chat-url> [runs]`.
