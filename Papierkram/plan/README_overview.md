# Papierkram: a private, local brain for your files

**Read first:** [FULL_PLAN.md](FULL_PLAN.md) (the whole day: what, who, when, the demo), then [RUNBOOK.md](RUNBOOK.md) (how to start, check, reset, change and fix things). Detail: [ARCHITECTURE.md](ARCHITECTURE.md), [DESIGN.md](DESIGN.md), [INFRA.md](INFRA.md).

**Update when:** the product idea, the stack or the page map below changes.
**Last verified:** 2026-12-11

Hackathon: LOCAL HACK, Copernicus Berlin × AMD, Fri 11 Dec 2026, hacking 12:00–17:00, demos 17:15.

## The product in one paragraph

Drop in any file: a letter photo, a PDF, a food menu, a voice memo, your private meeting notes. Papierkram reads it on the laptop and answers **20 fixed questions** about it (the "verticals": who, what, when, how much, deadlines, actions...). It files it into a **brain folder** sorted by category and date (the same rules as `sp_client_template`), and indexes it three ways: **BM25 words**, **EmbeddingGemma 2 vectors** (text, image and audio in one space) and the 20 verticals as filters. You chat on the left ("bring me my food menus"), and the right half of the screen turns into the right view. That's a grid when there are several hits, or the dedicated viewer when there is exactly one (image, audio player, PDF, text). The view can also be **generated** (timeline, comparison, table). Nothing leaves the laptop.

## Read in this order

| # | Page | What it settles |
|---|---|---|
| 1 | [`FULL_PLAN.md`](FULL_PLAN.md) | The whole day: what, why, roles, timeline, checkpoints, the demo script, cut list |
| 1b | [`RUNBOOK.md`](RUNBOOK.md) | How to start, check, reset, change and fix things |
| 2 | [`ARCHITECTURE.md`](ARCHITECTURE.md) | Processes, ports, models, data flow, database schema, API contracts |
| 3 | [`VERTICALS.md`](VERTICALS.md) | The 20 questions asked of every file, the JSON schema, the digest page |
| 4 | [`SEARCH.md`](SEARCH.md) | Hybrid search: BM25 + vectors + RRF, query expansion, the "one hit opens it" rule |
| 5 | [`DESIGN.md`](DESIGN.md) | Screen layout, viewers, the generative canvas and its block catalogue |
| 6 | [`RULES.md`](RULES.md) | Rules every person and every coding agent follows (also read by `AGENTS.md`) |
| 7 | [`DEMO.md`](DEMO.md) | Demo data to prepare, the 3-minute script, the pitch, judging angles |
| — | [`REVIEW_fable.md`](REVIEW_fable.md) | Independent architecture review (Fable, high effort). Where it disagrees with a page, the review wins unless the team decides otherwise at 11:15 |
| — | [`TEAM_PITCH.md`](../team/TEAM_PITCH.md) | What we build and why, to recruit the team |
| — | Design canvas | https://claude.ai/artifact/MEyaoQ41mfftSXNqHZYNDL (3 screens: many hits, single hit, generated view) |
| 8 | [`data/brain/`](../../data/brain/README.md) | The brain folder itself (empty skeleton, ready to fill) |

## Already on this Mac (measured 2026-12-11, M4 Pro 48 GB)

| Job | Model | File | Measured |
|---|---|---|---|
| Chat + tools + vision | **Qwen3.5-4B Q4_K_M** + `mmproj-Qwen3.5-4B-F16` | `~/Models/hackathon/bench/qwen/` | 54 tok/s, 3.0 GB RAM (3.6 GB at 8k context), GPQA 77%. The vision add-on is downloaded but **not yet tested** |
| Fast fallback chat | Qwen3.5-2B Q4_K_M | same folder | 108 tok/s, 1.5 GB, GPQA 46% |
| Smarter, slower | Qwen3.5-9B Q4_K_M | same folder | 33 tok/s (18 at 8k), 5.9 GB, GPQA 81% |
| Embeddings (text/image/audio) | **EmbeddingGemma 2** UD-Q4_K_XL + mmproj Q8 | `~/Models/hackathon/embeddinggemma-2/` | Text ~20 ms, image ~140 ms. Audio is **not yet tested** |
| Speech-to-text | **Moonshine** tiny-en 43 MB / medium-en 267 MB / small-de 117 MB | `~/Models/hackathon/moonshine/` | 6 s clip in 0.46 s / 1.4 s / 0.5 s |
| Start scripts | `start_embed.sh`, `stt.sh` | `~/Models/hackathon/` | Working |
| Old plan + model list | `HACKATHON_BRIEF.md` | `~/Models/hackathon/` | Reference |

## Models: tested and running

Full report, flags and start scripts: `~/Models/hackathon/MODELS_READY.md` (written by the model-tuning session). All three servers together use 7.6 GB. Both risks are gone: 4B vision read a German letter with every number right, and audio embeddings work. Extras: Kokoro (EN) and Piper Thorsten (DE) voice output, Moonshine speaker diarization (`moonshine-voice transcribe --speaker-ids --wav-path x.wav`, no `--model-path`). Smarter chat option: Ora Qwen4-35B-A3B 2.6bpw, now tested (tools, vision 7/7, JSON). With MTP it runs at 50 tok/s prose and 68 tok/s tool calls, but it is heavier on memory and slows more when it shares the server. Start it with `start_llm_chat_qwen4.sh` in place of `start_llm_chat.sh`.

## One-line start (morning)

```bash
cd ~/Models/hackathon && ./start_llm_chat.sh & ./start_llm_extract.sh & ./start_embed.sh &
```
