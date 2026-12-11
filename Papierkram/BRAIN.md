# Papierkram brain

| Field | Value |
|---|---|
| Event | LOCAL HACK, Copernicus Berlin × AMD, Fri 11 Dec 2026 |
| Status | building |
| Owner | Saif |
| Product | Papierkram: private, offline brain for your files |

## Team

| Name | Role | Contact | Notes |
|---|---|---|---|
| Saif | A — Models & ingest | | |
| | B — Search & API | | |
| | C — Chat & agent | | |
| | D — Canvas UI & demo | | |

## Timeline

| Date | Event | Source |
|---|---|---|
| 2026-12-11 | Models benchmarked and tested (Qwen3.5-4B chat, 2B extract, EmbeddingGemma 2 text/image/audio, Moonshine) | `models/MODELS_READY.md` |
| 2026-12-11 | Ora Qwen4-35B-A3B tested as a drop-in chat model on :8080 (tools, vision, JSON pass) | `models/MODELS_READY.md` |
| 2026-12-11 | Model session tested set B (9B chat + 2B extract + EmbeddingGemma + Parakeet, ~14 GB) and found Qwen4 Ora swaps next to the other servers | `../papierkram-models/MODELS_READY.md` |
| 2026-12-11 | Plan, architecture, design canvas and Fable review written | `plan/` |
| 2026-12-11 | Infrastructure page and one-page full plan written | `plan/INFRA.md`, `plan/FULL_PLAN.md` |
| 2026-12-11 | Private repo created: github.com/HeyitSaif/papierkram (first commit e4f781b) | GitHub |
| 2026-12-11 | Nanbeige4.3-3B (Q4_K_M) benchmarked against Qwen3.5-4B as chat model | `../notes/model-bench-2026-12-11/RESULT.md` |

## Decisions log

| Date | Decision | Source |
|---|---|---|
| 2026-12-11 | Chat on Qwen3.5-4B (MTP, vision) :8080; text extraction on Qwen3.5-2B :8081; photos to the 4B | `models/MODELS_READY.md` |
| 2026-12-11 | Kept a separate extract server against Fable's advice: chat holds 35 tok/s alongside | `plan/ARCHITECTURE.md` |
| 2026-12-11 | Chat stays on Qwen3.5-4B, not Nanbeige4.3-3B: same answer quality (80/80 vs 74/80), but Nanbeige is ~30% slower per token, writes 2.5× longer answers (median 22 s vs 6 s) and has no vision | `../notes/model-bench-2026-12-11/RESULT.md` |
| 2026-12-11 | Own neutral look with one red accent, no existing design system | `design/README.md` |
| 2026-12-11 | **Chat stays on Qwen3.5-4B** (Saif). 9B and Qwen4 stay on disk, not started | `plan/INFRA.md` |
| 2026-12-11 | **Every model loads once and stays in memory.** Speech-to-text moved from a new process per file to its own server on :8091; embeddings sent 64 per request; `./scripts/up.sh` starts, warms and checks all six processes (~8 GB) | `plan/INFRA.md` |
| 2026-12-11 | **Tesseract OCR layer added** next to the 4B's vision: instant words for photos and scans, every page of a scanned PDF (only page 1 before), fallback when the 4B fails. English data only until `deu` is installed; search folds umlauts | `plan/ARCHITECTURE.md` |
| 2026-12-11 | **Own build, not on top of paperless-ai** (Saif): our stack stays; add live chat with a live transcript and a voice-only mode. Search stays SQLite FTS5 + numpy: LanceDB, bm25s and sqlite-vec were all worse or slower on our German set | `plan/VOICE.md`, `../notes/search-bench-2026-12-11/RESULTS.md` |
| 2026-12-11 | **No rewrite: Python API, Node web, C++ llama-server** (Saif). Python + numpy answers a 50k-vector search in 2 ms against 32 ms (Go) and 31 ms (Node), with SQLite FTS5 built in; Go has the smallest idle process (7 MB) but no SQLite in its stdlib. The API is 0.4% of the stack's memory; the chat server's 8 GB prompt cache is the target | `../notes/lang-bench-2026-12-11/RESULT.md` |
| 2026-12-11 | **Models run only on Saif's laptop (the demo machine); git holds code only.** Team: Lily (creatiai) and Matteo (Matteomio16) on `frontend`; Gökhan on test data, use cases and pitch deck; Saif on backend and models | `../TEAM.md` |
| 2026-12-11 | **agy's model flags applied to the live stack** (Saif: "Yes, start"). Four model servers 17.0 GB → 3.4 GB footprint (chat 10 GB → 1.5 GB: prompt cache capped at 1 GB, q4 KV, MTP draft 4; extraction 5.6 GB → 0.5 GB: no unused mmproj); extraction's two calls now run at once (one file 4.5–11.1 s → 3.0–7.4 s); live check 79/80 (the one miss is the known Ostermorgen speech garble) | `../notes/agy-optimisation-2026-12-11/REPORT.md` |

## Open questions

| ID | Question | Owner | Needed by |
|---|---|---|---|
| Q1 | Do we try Lemonade as the chat backend (AMD angle)? | Saif | 12:30 |
| Q4 | Speech-to-text: stay on Moonshine or switch to **Parakeet TDT 0.6B v3** (German + English in one model, punctuation, ~2.4 GB; fixes the German memo transcribed in English)? Already wired: `STT_ENGINE=parakeet ./scripts/up.sh` | Saif | 12:00 |
| Q2 | Is a Ryzen AI laptop available to borrow at the venue? | Saif | 10:30 |
