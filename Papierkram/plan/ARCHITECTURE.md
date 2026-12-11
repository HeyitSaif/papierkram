# Architecture

**Update when:** a process, port, model, table, API route, tool or code file's job changes.
**Last verified:** 2026-12-11 11:30, against the running build (all six processes up, 13/13 API tests pass).

**Decided 11 Dec 13:30:** models stay in llama.cpp `llama-server` (C++), the brain API stays Python (FastAPI + numpy + SQLite), and the web and chat agent stay Node.
- Measured against Go, Node and Bun on the API's search path: Python was fastest (2 ms against about 30 ms), because numpy uses Accelerate BLAS.
- The API is 56 MB of a 13.9 GB stack, so the memory work goes into the model servers' flags.
- Numbers: [`../../notes/lang-bench-2026-12-11/RESULT.md`](../../notes/lang-bench-2026-12-11/RESULT.md).

Papierkram is six local processes on one Mac. Four hold a model each, loaded once at start-up. One is the brain API that does all the file work. One is the web app with chat on the left and the canvas on the right. Nothing listens on anything but `127.0.0.1`, and nothing calls the internet.

## 1. Processes (detail and memory: [INFRA.md](INFRA.md))

| Port | Process | Job | Code / script |
|---|---|---|---|
| 8080 | llama-server | **Chat + tools + vision.** Qwen3.5-4B Q4_K_M with MTP draft heads, mmproj F16, 2 slots | `papierkram-models/start_llm_chat.sh` |
| 8081 | llama-server | **Extraction.** Qwen3.5-2B Q4_K_M with MTP: the 20 verticals as JSON | `papierkram-models/start_llm_extract.sh` |
| 8090 | llama-server | **Embeddings.** EmbeddingGemma 2 + mmproj: text, image and audio in one 768-d space | `papierkram-models/start_embed.sh` |
| 8091 | Python | **Speech-to-text.** Moonshine DE + EN held in memory (`STT_ENGINE=parakeet` for Parakeet v3) | `papierkram-models/stt_server.py` |
| 8765 | FastAPI (uv, Python 3.12) | **Brain API.** Ingest, filing, index, search, file serving | `papierkram-api/papierkram/` |
| 3000 | Next.js 16 | **Web.** assistant-ui chat, canvas, `/api/chat` (AI SDK `streamText` + tools), `/api/brain/*` proxy | `papierkram-web/` |

Start everything: `./scripts/up.sh`. Chat stays on the 4B (decided 11 Dec). The 9B and Qwen4 scripts stay on disk, not started.

**On an AMD Ryzen AI laptop** (if one is lent): run the models in Lemonade instead (OpenAI-compatible) and point the env vars at it: `PAPIERKRAM_CHAT_URL`, `PAPIERKRAM_EXTRACT_URL`, `PAPIERKRAM_EMBED_URL` (API, `config.py`) and `CHAT_BASE_URL`, `CHAT_MODEL` (web, `papierkram-web/.env.local`, template `.env.example`).

## 2. The two flows

```
INGEST  (drop a file in the chat, or ./scripts/seed_demo.sh)
  browser ─► /api/brain/ingest ─► :8765 POST /ingest
     1 save to data/brain/inbox/, sha256 → duplicate? return the existing item
     2 kind from mime + extension (image | pdf | audio | text | email | other)
     3 instant index row + embedding of the file name  → searchable within ~1 s, status "processing"
       image / scanned PDF: Tesseract reads it now (~0.2 s, CPU) → findable by its words, not just its name
     ── background worker (2 workers) ──────────────────────────────────────────────
     4 get text:  pdf → pdftotext (scan → Tesseract on every page, 4 at a time, ~0.4 s/page; :8080 vision reads page 1)
                  image → :8080 vision reads it (7–13 s per letter); Tesseract's text if the 4B fails
                  Tesseract's reading of what the 4B read is also indexed for search (a second chance at ids)
                  audio → ffmpeg 16 kHz wav → :8091 speech-to-text (language auto: German model judges)
                  md/txt/eml → read
     5 20 verticals → :8081 (two JSON-schema calls, enum values in the prompt, maxItems on arrays)
       → extract.normalize() cleans amounts, dates, ids, IBANs
     6 file it: data/brain/<category>/<YYYY-MM>/<date>_<slug>.<ext> + .digest.md + a row in INDEX.md
     7 embeddings → :8090 in batches of 64: digest text, passages, image vector, 30 s audio chunks
     8 SSE event on /events → the web card goes from "reading…" to done

ASK  (type in the chat)
  browser ─► /api/chat (Next route) ─► :8080 Qwen3.5-4B picks a tool
     search_files ─► :8765 /search  (also with the user's own words, without the model's filters; a clear
                                     single hit wins and comes with its /context; "what's going on with X"
                                     reads the top 3 + linked files)
     read_files   ─► :8765 /context  (facts + best passages + linked files of 1-5 files: "understand")
     open_file    ─► :8765 /context
     browse_folder─► :8765 /browse
     get_deadlines─► :8765 /deadlines
     render_canvas─► :8765 /context for the ids (unknown ids refused; compare fields normalised);
                     JSON blocks validated with zod in the browser
  tool result streams back ─► left: short answer + tool chip
                            ─► right: canvas store turns the result into a view (grid | list | viewer | timeline | generated)
  On submit the web also fires a speculative /search so the canvas reacts before the model has answered.
```

## 3. Search (detail: [SEARCH.md](SEARCH.md))

`papierkram-api/papierkram/search.py`:
1. **Parse** the query: kind words ("photo", "Sprachnotiz"), categories, dates ("this month", "Dezember"), exact ids (tax numbers, invoice numbers).
2. **Expand** with the DE↔EN synonym list (Rechnung ↔ invoice, Speisekarte ↔ menu, …).
3. **BM25** over SQLite FTS5 with field weights (title, refs, entities, keywords, questions, full text).
4. **Dense** search: query vector against text, passage, image and audio vectors. Each kind has its own floor because EmbeddingGemma scores unrelated items 0.45–0.62: text 0.62, passage 0.67, image 0.66, audio 0.70, plus a 0.08 margin to the best hit.
5. **Weighted RRF** (k = 60) fuses the lists.
6. **Mode:** `single` when one result clears the floors or one document holds the exact id; `many` otherwise; `none` when nothing clears. Each result carries `why` (e.g. `bm25:entities`, `image-match`) and `hit` (audio second, PDF page, snippet).

Speed: 13–125 ms per search on the demo brain.

## 4. Data

```
data/brain/                      (not in git; layout follows sp_client_template's brain)
  INDEX.md                       one row per filed file
  <category>/<YYYY-MM>/<YYYY-MM-DD>_<slug>.<ext>        the original
  <category>/<YYYY-MM>/<YYYY-MM-DD>_<slug>.digest.md    title, summary, the 20 verticals, questions it answers
  inbox/                         uploads before filing
  .index/brain.sqlite            files, files_fts, facets, deadlines, vectors, chunks, meta
  .index/thumbs/  .index/work/   thumbnails, wav conversions, page renders
```

Categories: letters, bills, contracts, ids, health, tax, work, meetings, food, travel, home, receipts, photos, notes, other.
Vectors: 768-d float32 in SQLite, loaded into one numpy matrix at start-up (cosine in < 1 ms at this scale).
Schema: `papierkram-api/papierkram/store.py`. The 20 verticals: [VERTICALS.md](VERTICALS.md).

## 5. Brain API routes (`127.0.0.1:8765`, proxied by the web as `/api/brain/*`)

| Method | Route | Returns |
|---|---|---|
| GET | `/health` | `{ok: true}` |
| POST | `/ingest` (multipart `files`) | `[{id, status, title, path, duplicate?}]` |
| POST | `/items/{id}/reingest` | Runs extraction again for one file |
| GET | `/events` | SSE: `{id, status, title, category}` on every change |
| GET | `/search?q=&kind=&category=&from=&to=&limit=` | `{query, parsed, mode, reason, results: ItemCard[], took_ms}` |
| GET | `/items/{id}` | Card + verticals + full_text + transcript segments |
| GET | `/items/{id}/file` | The original (range requests, so audio seeks) |
| GET | `/items/{id}/thumb` | Thumbnail (image, PDF page 1, waveform) |
| GET | `/items/{id}/digest` | The `.digest.md` |
| GET | `/browse?path=` | Sub-folders + cards |
| GET | `/recent` | Latest filed cards (canvas home) |
| GET | `/deadlines?from=&to=` | Deadlines across all files |
| GET | `/context?ids=a,b&q=` | For 1–5 ids: card, facts (12 verticals), whole text (≤ 2500 chars) or the 3 best passages for `q`, and up to 6 linked files (same reference id, office or person). Code: `papierkram/understand.py` |
| GET | `/stats` | Counts per category and kind, queue, model health |

`ItemCard`: `id, title, summary, kind, mime, category, doc_date, path, name, status, urgency, sensitivity, duration_s, thumb_url, file_url, score, why[], hit?{start_s, page, snippet}`.

## 6. Chat tools (`papierkram-web/app/api/chat/route.ts`)

| Tool | Input | Canvas shows |
|---|---|---|
| `search_files` | `{query, kind?, category?, from?, to?}` | `single` → viewer; `many` → grid/list; `none` → empty state with suggestions |
| `read_files` | `{ids (1–5), question}` | 1 id → its viewer (keeps the audio position); several → those files (a compare table when the question says compare) |
| `open_file` | `{id}` | Viewer + facts drawer |
| `browse_folder` | `{path}` | Folder view |
| `get_deadlines` | `{from?, to?}` | Timeline |
| `render_canvas` | `{title, blocks[]}` | Generated view from the block catalogue ([DESIGN.md](DESIGN.md) §6) |

Model settings: temperature 0.2, max 900 output tokens, up to 6 steps; the last step is forced to text (`prepareStep` → `toolChoice: "none"`). The answer language is decided from the user's words (German/English) and stated to the model. The browser sends the open file's id (`body.open`), so "this letter" means it. Tools are built per request (`makeTools(ctx)`), no module globals. The system prompt (same file, `SYSTEM`) tells the model: always call a tool for files, 1–3 sentences, answer in the user's language, put names and numbers in the query, answer from a clear match instead of searching again, quote amounts and ids exactly with the file title. Each tool's `toModelOutput` sends the model a short text list, not the raw JSON.

## 7. Code map: where to change what

| To change… | Edit |
|---|---|
| A model, its flags or port | `papierkram-models/start_*.sh`, then [INFRA.md](INFRA.md) |
| What is extracted (the 20 verticals) | `papierkram-api/papierkram/extract.py` (schema, prompts, `normalize`) + [VERTICALS.md](VERTICALS.md) |
| How files are read (PDF, image, audio) | `papierkram-api/papierkram/media.py` |
| Filing, digest, INDEX.md, the worker queue | `papierkram-api/papierkram/ingest.py` |
| Embedding calls | `papierkram-api/papierkram/embed.py` |
| Ranking, synonyms, floors, single/many rule | `papierkram-api/papierkram/search.py` |
| Tables, vector cache | `papierkram-api/papierkram/store.py` |
| API routes | `papierkram-api/papierkram/api.py` |
| Paths, URLs, worker count | `papierkram-api/papierkram/config.py` (env vars `PAPIERKRAM_*`) |
| Tools, system prompt | `papierkram-web/app/api/chat/route.ts` |
| Which view a tool result opens | `papierkram-web/components/chat/tool-ui.tsx` + `lib/canvas-store.ts` |
| The canvas views (home, results, folder, timeline) | `papierkram-web/components/canvas/views.tsx`, `canvas.tsx` |
| Viewers | `papierkram-web/components/canvas/viewers/{image,pdf,audio,text}-viewer.tsx`, `item-viewer.tsx` |
| Facts drawer | `papierkram-web/components/canvas/facts-drawer.tsx` |
| Generated blocks (schema / render) | `papierkram-web/lib/blocks.ts` / `components/canvas/generated-view.tsx` |
| Chat thread, composer, file drop | `papierkram-web/components/chat/thread.tsx`, `ingest-adapter.ts`, `ingest-toasts.tsx` |
| Top bar | `papierkram-web/components/top-bar.tsx` |
| Colours, fonts, spacing | `papierkram-web/styles/tokens.css` (from [`../design/TOKENS.md`](../design/TOKENS.md)) |
| API client types | `papierkram-web/lib/brain.ts` |

## 8. Findings while building (keep: they explain odd-looking code)

- Dense floors are needed (see §3). Without them every query matched everything.
- Images: 4B vision reads the page, then the 2B extracts from the text (the 2B's own vision misreads).
- Moonshine's CLI gives no timestamps; the speech server uses `transcribe_without_streaming` for line start times (≈ every 9.6 s). The English model turns German audio into fluent English, so the German model decides the language (≥ 8 % German stop words).
- Audio vectors run in the background; every upload returns in under 1–2.5 s.
- Dates: a `YYYY-MM-DD` in the file name beats the model's guess, which tends to be today.
- `extract.normalize` fixes German amounts ("1.680,00"), zero amounts, dates in `reference_ids`, full IBANs (kept as "IBAN …1234") and "unknown" senders.
- An exact id is `single` only when one document carries it; a voice memo that mentions it doesn't count.
- German compounds: "Nebenkostenabrechnung" ≠ "Betriebskostenabrechnung" in BM25; synonyms patch it, a compound splitter would fix it.
- Hit selection weights rare words: the line with "Fristverlängerung" beats the line with "Finanzamt".
- Small models shorten questions ("Telefonat"): `search_files` also searches the user's own words (QA fix, 11 Dec).

## 9. Known gaps (owners in [FULL_PLAN.md](FULL_PLAN.md) §6)

- Ingest notice keeps saying "uploading" after the file is ready.
- Empty "no files" tool chips stay in the chat.
- PDFs use Chrome's built-in viewer (its toolbar shows "Save to Google Drive").
- Moonshine wrote the German memo in English; sender shows "Speaker" (Parakeet would fix the first).
- Not built: BRAIN.md timeline line, `reindex.sh`, compound splitter, favicon.
