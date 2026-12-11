# Akte models: ready to run

**Update when:** a model, quant, flag or start script changes.
**Last verified:** 2026-12-11 03:25, M4 Pro 48 GB, llama.cpp 1.1.1 (brew, build 12977), all three servers running at the same time.

## Start (three terminals, or `&`)

```bash
cd ~/Models/hackathon && ./start_llm_chat.sh      # 127.0.0.1:8080  chat + tools + vision
```
```bash
cd ~/Models/hackathon && ./start_llm_extract.sh   # 127.0.0.1:8081  20-field JSON extraction (+ vision)
```
```bash
cd ~/Models/hackathon && ./start_embed.sh         # 127.0.0.1:8090  embeddings: text, image, audio
```

All three together use **~7.6 GB RAM** (4.3 + 2.5 + 0.8). Thinking is off by default on both LLMs (`--chat-template-kwargs '{"enable_thinking": false}'`); a request can turn it back on with `"chat_template_kwargs": {"enable_thinking": true}`.

## Which set of models to run together (measured 05:00–05:30)

Memory each piece adds to the Mac (system memory before/after, GPU wired memory included):

| Piece | Adds | Speed | Quality |
|---|---|---|---|
| EmbeddingGemma 2 (:8090) | ~1.7 GB | text 4.6 ms each in batches of 64 (14.8 ms one by one), image 71–81 ms, audio ~130 ms | text, image, audio in one space |
| Qwen3.5-2B extractor (:8081) | ~3.0 GB | 95 tok/s, 20 fields in 8.5 s | JSON pass; misreads some photo text |
| **Qwen3.5-4B chat** | ~4.9 GB | 51 tok/s (MTP) | GPQA 77%, letter photo 6/7 |
| **Qwen3.5-9B chat** (`start_llm_chat_9b.sh`) | ~7 GB | 33 tok/s without MTP, 31 at 7k; MTP build downloading | GPQA 81%, letter photo **7/7**, tools + JSON pass |
| Qwen4-35B-A3B Ora chat | ~14 GB on the GPU + ~12 GB n-gram table (Ora's figure) ≈ 23–26 GB | 50 tok/s on a quiet Mac; **33 tok/s and 41 tok/s prefill when memory was full** | GPQA ~85%, letter photo 7/7 |
| Parakeet v3 STT (MLX, in the API process) | ~2.4 GB | 116–174 ms per 3–10 s clip, model kept loaded | punctuated, German and English with one model, more accurate than Moonshine |
| Moonshine STT (in-process) | ~0.3–0.5 GB | tiny 61 ms, medium 167 ms per 3 s clip, kept loaded (the CLI adds 0.5–1.5 s of start-up) | tiny and medium made date errors ("15th of June", "2024") |

The rest of this Mac (browsers, Claude, Bitdefender, Terminal, MongoDB, the Papierkram app and tests) used **~30 GB** with no model server running, and 15 GB of swap was already in use.

| Set | Models | Model memory | Verdict |
|---|---|---|---|
| **A. Lean** (what runs now) | 4B chat + 2B extractor + EmbeddingGemma + Moonshine | ~10 GB | always fits; fastest chat |
| **B. Balanced (recommended)** | **9B chat** + 2B extractor + EmbeddingGemma + **Parakeet** | ~14 GB | fits next to everything else; better letter reading and answers; chat 33 tok/s now, more with MTP |
| C. Smartest | Qwen4 Ora chat + 2B extractor + EmbeddingGemma + Parakeet | ~30 GB | only with other apps closed; today it pushed the Mac into swap and halved Qwen4's speed |

Switch chat from A to B: stop `start_llm_chat.sh`, run `./start_llm_chat_9b.sh` (same port 8080, same API). Speech: `.venv/bin/python -I stt_parakeet.py file.wav`, or load Parakeet once in the API process.

## Faster Qwen4 Ora: what was tried

- **MTP draft length 2** is best: 50 tok/s prose, 69 tok/s tool calls, 46 tok/s at 7k context (no drafting: 46 / 46 / slower at depth; draft 3: 45 / 70 / 38). Now set in `start_llm_chat_qwen4.sh`.
- **KV cache:** q8_0/q8_0 and f16/f16 are equally fast (llama-bench: 46.5 tok/s, 460 tok/s prefill, same at 4k depth). **Never mix them**: f16 K + q8_0 V fell to 6–30 tok/s and 93 tok/s prefill.
- **DFlash2 draft models** (gufo-org Q4_K_M, foobarbif Q8_0): 29–39 tok/s, slower than MTP on Metal. Not used.
- **Sparse-attention `top_k` 512** (`--override-kv qwen4exp.attention.indexer.top_k=int:512`): +23% prefill on a 14k-token document, same generation speed. Long-document quality not checked, so it is off by default.
- **MLX builds** (`mlx-community/Qwen4-35B-A3B-oQ4e-mtp`, `lmstudio-community/Qwen4-35B-A3B-MLX-4bit`): ~32–35 GB to download and about the same in memory, more than Ora's 2.6-bit build, so not tried here.
- The first Qwen4 benchmark (34 tok/s) was slowed by other work on the Mac; the clean figure without drafting is ~47 tok/s.

## What runs where

| Job | Model | File | Size | RAM | Speed / latency | Tested |
|---|---|---|---|---|---|---|
| **Chat + tools + vision** (:8080) | Qwen3.5-4B **Q4_K_M with MTP heads**, MTP draft 2 | `akte-models/qwen35-4b-mtp/Qwen3.5-4B-Q4_K_M.gguf` + `bench/qwen/mmproj-Qwen3.5-4B-F16.gguf` | 2.8 + 0.7 GB | 4.3–4.9 GB | 49–51 tok/s prose, 65 tok/s tool calls, 58 tok/s at 7k context; 7k-token prefill 570 tok/s; letter photo → JSON in ~9 s | yes: tool call, vision, JSON schema, 2 slots |
| **Extractor** (:8081) | Qwen3.5-2B **Q4_K_M with MTP heads**, draft 2 | `akte-models/qwen35-2b-mtp/Qwen3.5-2B-Q4_K_M.gguf` + `akte-models/qwen35-2b-mmproj/mmproj-F16.gguf` | 1.3 + 0.7 GB | 2.4–2.7 GB | 95 tok/s; one 20-field JSON in 8.5 s; two at once while chat runs: 13 s each, chat stays at 35 tok/s | yes: JSON schema, tool call, vision |
| **Embeddings** (:8090) | EmbeddingGemma 2 UD-Q4_K_XL + mmproj Q8_0 | `embeddinggemma-2/` | 0.17 + 0.53 GB | 0.8 GB | text ~20 ms, image ~140 ms, **audio ~130 ms** (first call ~600 ms), 768-d | yes: text, image, audio |
| Static fallback embedder | **blink-multilingual-64M** (model2vec, Nov 2026) | `akte-models/static/blink-multilingual-64M/` | 267 MB | ~0.3 GB | 1,000 short texts in ~1 ms after a 1.7 s load; 256-d | yes |
| (alternative static) | potion-multilingual-128M | `akte-models/static/potion-multilingual-128M/` | 521 MB | | 1,000 texts in 3 ms, 3.8 s load | yes |
| Speech-to-text | Moonshine tiny / medium-en, small-de | `moonshine/` (`./stt.sh file.wav [tiny\|medium\|de]`) | 43 / 267 / 117 MB | | 6 s clip: 0.46 / 1.4 / 0.5 s | yes (earlier) |
| Meeting transcript + speakers | Moonshine medium-streaming-en + diarization-community1 | `~/Library/Caches/moonshine_voice/` (auto) and `akte-models/moonshine-diar/` | 270 + 8 MB | | 10 s two-person clip: 3.0 s incl. start-up; speakers 0/1/0 correct | yes |
| TTS English | Moonshine kokoro_af_heart | `akte-models/moonshine-tts/` | 149 MB (both voices + G2P) | | 7.9 s of speech in 1.7 s (CLI incl. load) | yes |
| TTS German | Moonshine piper_de_DE-thorsten-medium | same | | | 6.1 s of speech in 1.3 s | yes |

## Commands for the non-server parts

```bash
cd ~/Models/hackathon && .venv/bin/moonshine-voice transcribe --quiet --speaker-ids --wav-path meeting.wav
```
```bash
cd ~/Models/hackathon && .venv/bin/moonshine-voice tts --language en_us --voice kokoro_af_heart --asset-root akte-models/moonshine-tts --text "Hello" --out out.wav
```
```bash
cd ~/Models/hackathon && .venv/bin/moonshine-voice tts --language de --voice piper_de_DE-thorsten-medium --asset-root akte-models/moonshine-tts --text "Hallo" --out out.wav
```
```python
from model2vec import StaticModel
m = StaticModel.from_pretrained("/Users/mac/Models/hackathon/akte-models/static/blink-multilingual-64M")
vecs = m.encode(["Mietvertrag Kündigungsfrist", "food menu"])   # 256-d, normalise before cosine
```

Audio embedding (same as image, only the bytes differ): `GET /props` → `media_marker`, then
`POST /embeddings {"content":[{"prompt_string":"title: none | text: <marker>","multimodal_data":["<base64 16 kHz mono WAV>"]}]}`.
Queries use `task: search result | query: ...`. Example: `akte-models/scripts/embed_audio_test.py`.

## Quant and speculative-decoding comparison (Qwen3.5-4B, same flags, 2 slots)

| Variant | Prose tok/s | Tool call tok/s | Chat while extracting | RAM | Verdict |
|---|---|---|---|---|---|
| Q4_K_M (bench file), no draft | 48 | 48 | 35 chat / 38 extract | 4.5 GB | good baseline |
| **Q4_K_M (MTP file) + MTP draft 2** | **51** | **65** | **37 / 50** | 4.9 GB | **chosen** |
| Q4_K_M + MTP draft 3 / 5 | 46 / 46 | 67 / 101 | 39 / 55 · 27 / 44 | 5.4 GB | longer drafts help one tool call, hurt parallel work |
| Unsloth UD-Q4_K_XL, no draft / MTP 4 | 35 / 36 | – / 73 | – | 4.5 GB | **slower on Metal** than Q4_K_M, same answers |
| Q8_0, no draft / MTP 3 | 31 / 38 | 31 / 65 | – | 5.5–6.1 GB | not worth it: same test scores, 35% slower |
| Q4_K_M + DFlash draft (AtomicChat Q8_0, 0.7 GB), 4 / 8 | 54 / 36 | 58 / 40 | 28 / 44 | 5.3–6.0 GB | best pure prose, worse for tools and parallel |

Flag findings: `-b 4096 -ub 2048` gives +7% prefill over the default; q8_0 KV gives the same speed as f16 and saves ~0.5 GB; `--kv-unified-per-slot 16384 -np 2` gives two full 16k slots.

## Extraction recipe (needed, not optional)

Both found by testing; `akte-models/scripts/test_llm.py` has the working schema and prompt.
1. **Put the enum values in the system prompt.** With only the JSON-schema grammar, the model started writing "Finanzamt…" and the grammar forced the only category beginning with "f": `food`. Listing the 15 categories in the prompt fixed it (`tax`).
2. **Give every array `maxItems`** (keywords 15, questions 5, items 40, others 3–8). Without it Qwen3.5-2B looped inside a list until `max_tokens` and returned broken JSON. With caps it passes all checks: category, deadline 2027-01-15, Aktenzeichen and €25 found.

## Test results (synthetic German Finanzamt letter, `akte-models/test/letter_de.png`, slightly rotated and blurred)

- 4B vision: Steuernummer, Aktenzeichen, date, deadline, €25,00 and phone all exact. It named the signer "Schneider" as sender, not the Finanzamt; ask for "issuing office" if that matters.
- 2B vision: also 5/7, but it read "ESt" as "EST". Use the 4B for photographed letters and the 2B for text that is already extracted (PDF text layer, transcripts).
- Tool call (`search_files`, `--jinja`): correct on 4B and 2B, `{"query":"food menus","category":"food"}`.
- So no extra OCR model was downloaded (step 7 skipped: Qwen3.5-4B read every number correctly).

## Smarter chat option: Ora Qwen4-35B-A3B (tested 03:50, `./start_llm_chat_qwen4.sh`)

Ora **Qwen4-35B-A3B 2.6 bpw** + `bench/qwen/ora-mmproj/mmproj-Qwen4-35B-A3B-BF16.gguf` (0.9 GB), Ora's recipe (`--spec-type draft-mtp --lazy-mode off`, `--reasoning off`) with the same slot and batch flags as the 4B. Same tests, same letter:

| | Qwen3.5-4B (chosen) | Qwen4-35B-A3B Ora |
|---|---|---|
| Prose tok/s | 51 | 50 (34 without MTP) |
| Tool call | pass, 65 tok/s | pass, 68 tok/s |
| Vision, letter photo | 6/7 (signer as sender) | **7/7** (names the Finanzamt as sender) |
| 20-field JSON schema | all 4 checks | all 4 checks, richer German titles |
| 7k-token document | 570 prefill / 58 gen | 458 prefill / 52 gen |
| Chat while extracting on the same server | 37 / 50 | 24 / 38 |
| Memory | 4.3–4.9 GB | 3.2 GB process + 23 GB of memory-mapped weights (12–14 GB peak RSS in llama-bench); 13% system memory free with it and the other three servers running |
| GPQA-Diamond | 77% | ~85% |

Verdict: it is as fast as the 4B for a single chat and better at reading letters, but slower when chat and extraction share it, and it takes most of the free RAM. Use it as the chat model on :8080 (stop `start_llm_chat.sh` first) with extraction staying on the 2B at :8081, if answers from the 4B are too weak.

## What failed or was skipped

- Moonshine `--model-path` needs the inner folder (`moonshine/.../tiny-streaming-en/<version>/`, as `stt.sh` uses it); with it, diarization also works (1.05 s for a 10 s clip with the model kept loaded). German diarization is not tested.
- `--cache-reuse` is disabled by llama-server whenever `--mmproj` is loaded ("not supported by multimodal"), so it is left out. Prompt caching per slot still works.
- The audio input in the embedding server is marked "experimental" in the log; retrieval was correct on the two test clips.
- The first long request after a server start runs at ~18 tok/s while Metal warms up; send one short warm-up request at app start.
- z-lab's own DFlash draft is safetensors only; the GGUF conversion from AtomicChat was used.
- Stopped, not finished: Qwen4 unsloth UD-Q2_K_XL (partial in `bench/qwen/ud-q2/`) and Ora 3.5 bpw. `curl -C -` resumes them.

## Files that are not used by the start scripts (delete only if Saif says so)

`akte-models/qwen35-4b-mtp/Qwen3.5-4B-UD-Q4_K_XL.gguf` (3.0 GB), `.../Qwen3.5-4B-Q8_0.gguf` (4.6 GB), `akte-models/qwen35-2b-mtp/Qwen3.5-2B-UD-Q4_K_XL.gguf` (1.4 GB), `akte-models/dflash/` (0.7 GB), `akte-models/static/potion-multilingual-128M/` (0.5 GB), `bench/qwen/Qwen3.5-4B-Q4_K_M.gguf` and `Qwen3.5-2B-Q4_K_M.gguf` (non-MTP copies, 4 GB), the bench models (Gemma, Inkling, Qwen 9B, Qwen4 Ora: ~45 GB). Disk free now: 74 GB.

## Test scripts

`akte-models/scripts/`: `test_llm.py <port> [image] [--only speed,tools,vision,json,parallel]`, `both.py` (chat while extracting), `longdoc.py`, `embed_audio_test.py`, `static_bench.py`, `make_letter.py`, `serve.sh`, `rss.sh`.
