# Papierkram: architecture review (Fable)

**Written:** 2026-12-11, against README, ARCHITECTURE and VERTICALS as they stood at 03:00.
**Checked on this Mac:** `llama-server` 1.1.1 has every flag named below; SQLite is 3.54.1; `lemonade` and `gaia` are not installed. **From their docs:** Lemonade ships a macOS `.pkg` (Metal llama.cpp) on `127.0.0.1:13305/api/v1`; GAIA is `amd-gaia` (Python, `Agent` + `@tool`) and expects Lemonade behind it. **Not checked:** anything needing a GPU run; AI SDK v7 and assistant-ui versions (pin what the scaffold installs).

## 1. Verdict

The shape is right, but it is sized for two days.

| Over-built for 5 hours | Missing | Risky on stage |
|---|---|---|
| A second LLM server for extraction | Thinking off for Qwen3.5; otherwise every call pays hidden tokens | Vision mmproj and audio embeddings are untested, and the demo leans on both |
| `video`, `email`, docx, diarization, waveform thumbs | `chunks` table (in the diagram, not the schema); seek-to-hit needs it | 900 output tokens at 54 tok/s is ~17 s per file, not the 3–10 s budgeted |
| `facets` table, 256-d float16 vectors, SSE | A latency budget for the ask path; a golden query set | Next dev mode compiling on first click; `next/font` or a CDN worker fetching with Wi-Fi off |
| Kit-readable DB. The kit's `query.py` selects `entity`, `purpose`, `certainty` and joins on `path`, so it fails on this schema | Score floors for dense lists (a dense list always returns something) | The 4B model picks the wrong tool or emits a broken canvas spec |
| model2vec; `browse_folder` and `draft_text` as LLM tools | Warm-up, health checks, brain snapshot/restore, offline preflight | Auto-opening the wrong file |

Keep from the kit: folder rules and the digest `.md`. Drop the claim that kit tools can read the database.

## 2. Recommended architecture

Four processes.

| # | Process | Port | Notes |
|---|---|---|---|
| 1 | llama-server, Qwen3.5-4B + mmproj | 8080 | `-np 2 --kv-unified-per-slot 8192 --reasoning off --jinja -fa on`; chat and extraction share it |
| 2 | llama-server, EmbeddingGemma 2 | 8090 | As `start_embed.sh`; `--embeddings` wants a dedicated server |
| 3 | FastAPI brain API | 8765 | Ingest, search, files; one in-process worker queue |
| 4 | Next.js, `next build && next start` | 3000 | Chat route and canvas; rewrite `/brain/*` to 8765 so there is no CORS |

- **One LLM server with two slots.** The GPU is the limit, not RAM; two servers fight for it just the same and double what can die on stage. The ingest worker pauses while a chat request is streaming.
- **FastAPI + Next.** Moonshine and numpy are Python; assistant-ui needs the Node route. The HTTP contract lets two people work apart. Next-only would put a background queue inside route handlers.
- **numpy, not sqlite-vec.** Under 5,000 vectors a matrix product takes microseconds, with no extension to load. Store float32 768-d blobs in SQLite, one matrix per modality in memory. Skip MRL truncation and quantisation: it's 15 MB.
- **Lemonade on the Mac: a switch, not the base.** Install the `.pkg` before noon (needs Wi-Fi and your password). Give it 20 minutes: does it load the Qwen GGUF with mmproj and pass `json_schema` through? If yes, the chat LLM runs on Lemonade and the judges see its log. Embeddings stay on raw llama-server: image embedding uses its native `multimodal_data` format, and I doubt Lemonade forwards it.
- **GAIA: a second front door.** One file, `gaia_agent.py`, ~40 lines: an `Agent` with three `@tool` functions calling `/search`, `/items/{id}`, `/deadlines`. Show it in a terminal for 15 seconds: "same brain, driven by GAIA". Keep it out of the main chat path; confirm class names at the 10:30 workshop.

## 3. Search

**Speculative search first, LLM second.** On submit the client calls `/search` directly and paints the canvas in under 100 ms; the LLM's tool call then confirms or replaces it. This is the biggest speed win, and it covers tool misfires.

| Topic | Decision |
|---|---|
| FTS5 weights (`bm25()`) | `reference_ids` 10, `title` 8, `entities` 5, `keywords` 4, `questions` 3, `summary` 3, `items` 2, `full_text` 1 |
| Query building | Drop DE+EN stopwords, join terms with OR, prefix on the last term. The kit's AND is too strict for "bring me my food menus" |
| German compounds, typos | A second FTS table with `tokenize='trigram'` over title, keywords, entities and ids. Store ids normalised (no spaces, slashes, dots) |
| doc2query | The 5 questions go into FTS and are each embedded as their own vector with the query prefix; take the max per file |
| Dense lists | Separate lists for text (digest + questions + chunks), image and audio. Never compare raw cosines across modalities. Each list has a floor (text starts at 0.62 from your 0.75 / 0.57 measurement) |
| Fusion | Weighted RRF, k=60: BM25 1.0, text 1.0, image 0.5, audio 0.5. RRF orders; it does not give confidence |
| Query expansion | No LLM call by default: index-time DE+EN keywords and the multilingual embedder cover it. One LLM call only when BM25 is empty and dense is under its floor |
| model2vec | Skip. EmbeddingGemma text is 20 ms; cache query vectors |

**Open directly when** the query is not plural or a pure filter ("menus", "alle", kind-only), and one of:
1. A query token equals a normalised reference id or file name.
2. Only one result clears the floors.
3. The top file is rank 1 in both BM25 and text-dense, its cosine leads the second by ≥ 0.05, and its BM25 score is ≥ 1.5× the second.

Otherwise show the grid. The viewer always carries an "N more matches" chip, so a wrong open costs one click. Tune the numbers on a 20-query golden file and run it at every checkpoint.

## 4. Extraction

- **Two calls on one cached prefix.** Put the document text first and the instruction last. Call A, the *card* (title, summary, category, doc_type, doc_date, sender, language, urgency), is ~120 tokens and 2–3 s; the file is filed and shown. Call B, the other 12, reuses the cached prompt. Smaller schemas are also more reliable.
- **Schema:** `response_format: json_schema`, enums for category, urgency and sensitivity, `maxItems` on every array (items 12, keywords 15) so temperature 0 cannot loop. Order `summary` before `category`. Check `finish_reason == "length"`; validate with pydantic; retry once.
- **Model:** 4B for both. Move call B to the 2B only if it passes the golden files.
- **Vision:** two steps. The VLM transcribes the image to plain text with no grammar, then extraction is text-only for every kind. Resize to ~1,536 px on the long side. Test on five letters first thing; if an Aktenzeichen digit is wrong, use on-device OCR for the text (Apple Vision through `ocrmac`, or tesseract with `deu`; I have not verified either here) and keep the VLM for a one-line description.
- **Long files:** head 2,000 + tail 500 tokens for extraction (measure prompt-eval speed first). Full text goes into `chunks` (per PDF page, per ~30 s of transcript with `start_s`), each chunk in FTS and embedded. That gives seek-to-hit without audio embeddings.
- **German + English:** English prompt, names and ids verbatim, summary in English, keywords in both. For audio, run the first 10 s through both Moonshine models and keep the one with more stopword hits.

## 5. Generative UI

The model should choose a view, never write the data. Tool results map to views in code: search → grid or viewer, deadlines → timeline. For the rest there is one tool:

`show_view({view, ids, fields?, title})` with `view` ∈ `grid | viewer | facts | table | timeline | comparison`, and `fields` an enum of vertical keys.

The renderer fetches values by id, so no amount on screen is invented. Validate with a strict zod discriminated union, reject ids not in the last tool results, and fall back to the default view on any failure. For the 4B: four tools total (`search_files`, `open_file`, `get_deadlines`, `show_view`), flat schemas, two worked examples in the system prompt, temperature 0.2.

## 6. Risks and cut list

| # | Risk | Mitigation |
|---|---|---|
| 1 | Vision misreads letters | Test first; OCR fallback |
| 2 | Slow live ingest | Seed 30–40 files; ingest one short file live; card call first |
| 3 | Something fetches the network | Local fonts, `HF_HUB_OFFLINE=1`, browser-native PDF viewer; run preflight with Wi-Fi off at 13:00 and 16:00 |
| 4 | Tool misfire | Speculative search; four tools |
| 5 | Wrong auto-open | Golden set; "N more" chip |
| 6 | Thinking tokens or truncated JSON | `--reasoning off`; `maxItems`; length check |
| 7 | Chat slows during ingest | Worker pauses while chat streams |
| 8 | Lemonade or GAIA eats the afternoon | 20- and 45-minute limits, one owner |
| 9 | Demo state is dirty | `reset_brain.sh` restores a snapshot in 2 s |
| 10 | Venue noise, cold models, sleep | Pre-recorded memo, warm-up requests, `caffeinate`, backup video at 16:30 |

**Cut in this order at 15:00:** native audio vectors → LLM query expansion → `comparison` and model-chosen views (keep timeline and facts) → folder browse, stats, canvas history → live mic → PDF page hits → GAIA file. Never cut: drop → card → search → viewer, the Wi-Fi-off run, Lemonade visible, the backup video.

## 7. Build order

A = ingest and extraction, B = store, search and API, C = web, D = models, Lemonade, GAIA, demo data and pitch.

| Time | Checkpoint | Done means |
|---|---|---|
| 12:00–12:30 | Contract freeze | `ItemCard`, `/search` response and the verticals schema agreed; three mock `ItemFull` JSONs for C; servers up and warmed |
| 13:00 | Walking skeleton | Drop a text file → SQLite row → BM25 → grid in the canvas, with fake verticals. D runs the first offline preflight |
| 14:00 | Real pipeline | Card + details for text, PDF and image; hybrid search; image, PDF and text viewers; chat `search_files` works |
| 15:00 | Cut decision | Audio with seek; single-hit rule passes the golden set; timeline and facts; brain seeded |
| 16:00 | Feature freeze | Full run with Wi-Fi off; Lemonade switch tried; GAIA file runs; latency and RAM numbers on screen |
| 16:30 | Backup video | Then rehearse twice, snapshot the brain, stop at 16:50 |
