# Papierkram: technical documentation

Papierkram is a private, proactive agent for paperwork that runs entirely on one laptop. You drop in letters, scans, photos, PDFs or voice memos. It reads them, files them, links related files, and prepares the next step before you ask: a payment checked against your bank statement, an appointment checklist, a drafted reply letter. You can also ask it questions by typing or out loud. Nothing is uploaded: every model and every byte stays on `127.0.0.1`.

Built for LOCAL HACK (Copernicus Berlin × AMD), 11 December 2026. All numbers below were measured on the team's laptop: Apple M4 Pro, 48 GB, macOS 15, llama.cpp 1.1.1 with Metal and flash attention. The raw measurements are in `notes/` (linked in each section).

**Contents**

1. System overview
2. The models, and why we chose them
3. The pipeline: from a dropped file to a card
4. Accuracy: how we made it trustworthy
5. Speed and memory: how we made it fast
6. Search
7. The agent: chat, tools and voice
8. Interfaces: dashboard and desktop bird
9. Privacy and security
10. Running it
11. Testing and benchmarks
12. Limits and next steps
13. Where to find what

---

## 1. System overview

Six processes on one machine. Four of them hold one model each, loaded once at start-up and kept in memory. The brain API does the file work, and the web app is the dashboard and chat.

```
                       ┌──────────────── 127.0.0.1 only ────────────────┐
 Next.js web  :3000 ───┤  /api/chat ──► :8080  Qwen3.5-4B   chat, tools, vision
 (dashboard, chat)     │  /api/brain/* ──► :8765  brain API (FastAPI, Python)
                       │                    ├──► :8081  Qwen3.5-2B   extraction (~20 fields, JSON)
 Electron bird ────────┤                    ├──► :8090  EmbeddingGemma 2  text/image/audio vectors
 (desktop, voice)      │                    ├──► :8091  Moonshine  speech to text (DE + EN)
                       │                    └──► SQLite FTS5 + numpy vectors, plain folders on disk
                       └────────────────────────────────────────────────┘
```

| Port | Process | Job | RAM |
|---|---|---|---|
| 8080 | llama-server | Chat, tool calls, reading scans (vision). Qwen3.5-4B Q4_K_M with MTP draft heads | 1.5–2.4 GB |
| 8081 | llama-server | Extraction of ~20 fields per document as JSON. Qwen3.5-2B Q4_K_M with MTP | 0.5–0.9 GB |
| 8090 | llama-server | Embeddings: text, image and audio in one 768-d space. EmbeddingGemma 2 | 0.7–0.9 GB |
| 8091 | Python | Speech to text: Moonshine German and English models held in memory | 0.6–0.9 GB |
| 8765 | FastAPI (Python 3.12) | The brain: ingest, filing, rules, cards, search, files, voice WebSocket | ~0.1 GB |
| 3000 | Next.js 16 | Dashboard, chat (AI SDK `streamText` with tools), proxy to the brain | ~0.1 GB |

**Total for the four models: about 3.5–4.5 GB of memory.** Before tuning it was 13.9 GB (see §5).

Every model server speaks the OpenAI-compatible HTTP API. That is why the stack can move to AMD's Lemonade server, which serves the same API, by changing environment variables only (`PAPIERKRAM_CHAT_URL`, `PAPIERKRAM_EXTRACT_URL`, `PAPIERKRAM_EMBED_URL`, `CHAT_BASE_URL`, `CHAT_MODEL`). **We have not yet run it on AMD hardware.**

**The language split was a measured decision.** On the API's hot path (FTS5 query plus a top-10 over 50,000 vectors) we benchmarked Python, Go, Node and Bun:
- **Python with numpy** answered in 2 ms against about 30 ms for Go and Node, because numpy uses the BLAS matrix units.
- **The API is small:** 56 MB of a 13.9 GB stack, so a rewrite would win nothing.
- **What stays where:** models stay in C++ (llama.cpp), the brain stays in Python, and the web app and chat agent stay in Node.
- Details: `notes/lang-bench-2026-12-11/RESULT.md`.

---

## 2. The models, and why we chose them

The goal was the smallest open models that are good enough at each job, every one of them running at the same time, on a laptop, with room to spare.

### Chat, tools and vision: Qwen3.5-4B (Q4_K_M, MTP draft heads, thinking off)

**Why this one:**
- **One model does three jobs:** it calls tools reliably, answers in German and English, and reads letter scans with its vision projector. That avoids a fifth model in memory.
- **Measured against Nanbeige4.3-3B** on the same demo conversation, 2 runs, 80 checks (`notes/model-bench-2026-12-11/RESULT.md`):

| Model | Checks | Median answer | Read prompt | Write |
|---|--:|--:|--:|--:|
| **Qwen3.5-4B** | **80/80** | **6.4 s** | 659 tok/s | 64 tok/s |
| Nanbeige4.3-3B | 74/80 | 22.1 s | 466 tok/s | 46 tok/s |

  Nanbeige wrote 2.5× longer answers and missed a real deadline twice. It is also text only, so scans would still need Qwen.
- **Bigger models are on disk but not started.** Qwen3.5-9B ran at 33 tok/s, too slow for a live answer. A 35B mixture-of-experts model pushed the Mac into swap next to the other servers.
- **Thinking is off** (`enable_thinking: false`). The answers stay short and the first tool call comes in about 3 s.

### Extraction: Qwen3.5-2B (Q4_K_M, MTP, text only)

**Why this one:**
- **Speed:** extraction runs on every file in the background, so speed matters more than eloquence.
- **Against the 4B** on the same prompt: the 4B got 1 more date out of 12 and 1 more document date out of 6, at twice the time (21 s against 11 s per file). The 2B plus a rules pass (§4) beats both models alone.
- **Text only:** the 2B's own vision misread scans, so the 4B reads the page and the 2B extracts from that text. We dropped the 2B's unused 637 MB vision projector.

### Embeddings: EmbeddingGemma 2 (UD-Q4_K_XL + vision/audio projector)

**Why this one:**
- **One vector space for text, images and audio.** A photo or a voice memo is findable without a transcript. Image vectors alone put the right photo first for 34 of 38 queries; audio vectors alone, 9 of 10.
- **Measured on 48 hand-labelled queries:**

| Model | First hit | MRR |
|---|--:|--:|
| **EmbeddingGemma 2 Q4** (raw text + 2B digest) | **40/48** | **0.893** |
| EmbeddingGemma 2 Q8_0 | 41/48 | 0.908 |
| potion-multilingual-128M (static) | 38/48 | 0.871 |

  Q8 gains 1 query in 48 at almost twice the size, so we kept Q4. Details: `notes/search-bench-2026-12-11/RESULTS.md`.

### Speech to text: Moonshine (small-streaming-de + medium-streaming-en)

**Why this one:**
- **Small and fast:** about 0.9 GB for both languages, loaded in 1.2 s; 0.6 s for a 6 s clip and 1.4 s for a 20 s clip.
- **Streaming:** the desktop bird shows words while you speak.
- **The German model decides the language** (≥ 8 % German stop words). The English model would turn German speech into fluent but wrong English.
- **Alternative:** Parakeet TDT 0.6B v3 (DE + EN in one model, ~2.4 GB) can be switched on with `STT_ENGINE=parakeet`.

### OCR: Tesseract (CPU)

A scan is searchable by its words about 0.2 s after upload, before any model has looked at it. It is also a second reading that catches IDs the vision model misreads.

---

## 3. The pipeline: from a dropped file to a card

`papierkram-api/papierkram/ingest.py`, `media.py`, `extract.py`, `rules.py`, `understand.py`, `proactive.py`. Full walk-through: `Papierkram/plan/HOW_THE_BRAIN_WORKS.md`.

```
DROP ─► 1 save to inbox, sha256 (a duplicate returns the existing file)
        2 kind from mime + extension (image | pdf | audio | text | email)
        3 instant index row + file-name embedding; Tesseract for scans  → searchable in ~1 s
   ── 2 background workers ─────────────────────────────────────────────────
READ    4 text: PDF → pdftotext (scans: Tesseract, 4 pages at once); image → 4B vision;
          audio → ffmpeg 16 kHz → Moonshine; md/txt/eml → read
UNDERSTAND 5 ~20 fields → 2B, as two JSON-schema calls in parallel (sender, what they want,
          amounts, deadlines, reference ids, people, category, summary, questions it answers…)
        6 rules pass: code checks every date, amount and IBAN against the text (§4)
FILE    7 data/brain/<category>/<YYYY-MM>/<date>_<slug>.<ext> + .digest.md + a row in INDEX.md
CONNECT 8 embeddings (batches of 64): digest, passages, image vector, 30 s audio chunks;
          links to other files by the same reference id, office or person, each with a proof line
ACT     9 skills build cards: pay-invoice, appointment-checklist, reply-letter
        10 SSE event → the dashboard card changes from "reading…" to done
```

**The cards are built by skills** (`papierkram-api/skills/*/SKILL.md`, code in `proactive.py`):
- **pay-invoice:**
  - payee, IBAN, amount, reference and due date;
  - checked against the bank statement; it shows "8,00 + 55,08 = 63,08" when a reminder adds a fee to an unpaid amount;
  - exports the transfer details.
- **appointment-checklist:**
  - which documents an appointment needs;
  - which of them are already in the brain, linked to the file that proves it;
  - which are missing, for example "4 of 7".
- **reply-letter:**
  - a German reply built from a template, with the right reference numbers;
  - plus a plain-English summary of what the letter asks.

A card is only shown if its checks pass. Every number on it shows the line of the file it came from (`sources[].quote`).

---

## 4. Accuracy: how we made it trustworthy

**The principle: models read and write, code decides.** Models read pages, transcribe speech, extract fields and phrase answers. Code decides anything a person would act on: which deadlines are real, the amount due, whether a bill is already paid, which files belong together, and whether a card is shown.

**Why: we measured the model alone first.**
- On the 37 demo files the 2B got 15 of 50 deadlines wrong: a court date of 17.12 instead of 23.12, "by Monday" placed in the wrong week, and invented deadlines of "today".
- It got the main amount right in only 1 of 15 bills.
- Asking the 4B instead, or rewording the prompt, did not fix the amounts.

### What we built (each step measured)

1. **Rules pass, no model, about 10 ms per file** (`papierkram-api/papierkram/rules.py`):
   - **Deadlines:**
     - each one is kept only if its date is written in the text, or can be computed from it ("binnen zwei Wochen ab Zustellung");
     - otherwise it is moved to the computed date, or dropped;
     - start dates ("gültig ab", "Vertragsbeginn") are not deadlines.
   - **The amount due:** the largest amount on a "total / zu zahlen / offen" line, marked as coming from a rule.
   - **Payment details:** IBAN, payee and purpose read from the text; the IBAN is validated.
   - **Already paid:** a paid marker in the text stops a payment card.
   - **The document date:** a date in the file name beats the model's guess, which tends to be "today".
   - **Result on the hand-labelled set:**

     | | Key dates | Amounts |
     |---|--:|--:|
     | 2B alone | 10/12 | 1/7 |
     | 2B + rules | **12/12** | **7/7** |

     Wrong deadlines across the demo files fell from 15 to 1, and no correct row was lost.
2. **Normalisation** (`extract.normalize`):
   - German amounts ("1.680,00");
   - zero amounts;
   - dates that leaked into reference IDs;
   - full IBANs (stored masked as "IBAN …1234");
   - "unknown" senders;
   - any ID that is not literally in the text is dropped.
3. **Strict structured output:**
   - JSON-schema calls with the enum values written into the prompt and `maxItems` on arrays, so the 2B cannot loop or invent categories;
   - money is asked together with deadlines, because the 2B dropped it when it came 8th in a 10-field call.
4. **Two readers for every scan:**
   - the 4B vision reads the page and Tesseract reads it too;
   - both texts are indexed, which gives IDs a second chance;
   - if the 4B fails, Tesseract's text is used.
5. **Grounded chat** (`papierkram-web/app/api/chat/route.ts`):
   - the model must call a tool for any question about files, and answer only from what the tool returned;
   - amounts and IDs are quoted exactly, with the file title;
   - `render_canvas` refuses unknown file IDs, and the canvas blocks are validated with zod in the browser;
   - temperature 0.2;
   - the last step is forced to text, so it cannot loop on tools.
6. **Links need proof.** Two files are linked only with a reason and the line that shows it, for example "same reference 492 718 305".

**The result:** the chat model passes **80/80** checks on the demo conversation, and every number on every card traces back to a line in a file.

---

## 5. Speed and memory: how we made it fast

### Principles

- **Load every model once.** It stays in memory; nothing loads a model per request. `./scripts/up.sh` warms each one with a throwaway request.
- **Give each job the smallest model that does it:** 4B for chat and vision, 2B for extraction, a small embedder, a small speech model.
- **Make the user wait as little as possible.** A file is indexed and searchable in about 1 s. The slow model work runs on two background workers, and the card updates live over server-sent events.
- **Run in parallel where it is safe:**
  - the 2B's two extraction calls run at the same time on 2 slots;
  - Tesseract reads 4 pages at once;
  - embeddings go in batches of 64.

### Server tuning (measured; full table in `notes/agy-optimisation-2026-12-11/REPORT.md`)

Every change was tested on spare ports against the demo data, with quality checked at each step.

| Server | Before | After | What changed |
|---|---|---|---|
| **Chat :8080** | 9,640 MB live; median 7.18 s; 79/80 checks | **1,860 MB** (−81 %); median **6.75 s**; **80/80** | Capped the prompt cache (`--cache-ram 1024 -ctxcp 8`: the default 8 GB cache had grown without limit); q4 KV cache; unified KV shared by 2 slots (`-kvu`, 24k); MTP draft 4 (**74–109 tok/s**); `-b 2048 -ub 512` |
| **Vision on :8080** | 8.66 s per letter scan | **3.61 s**, identical 847-character output | Smaller micro-batch (`-ub 512`), warm server |
| **Extraction :8081** | 2,733 MB; 8.9 s mean, 21.4 s worst per file; 100/110 | **808 MB** (−70 %); **4.2 s mean, 5.3 s worst**; **103/110** | Dropped the unused 637 MB vision projector; q4 KV; MTP draft 3; the two field calls run in parallel |
| **Embeddings :8090** | image 1,574 ms | **592 ms** (2.7× faster) | `-c 4096 -b 4096 -ub 1024`; text stays ~5.5 ms each in batches of 64 |
| **Speech :8091** | 2.0–3.8 s on English clips | **−26 to −29 %**, identical text | A 5-second German probe decides the language instead of transcribing the whole clip twice |
| **Whole stack** | **13.9 GB** | **4.1 GB** (peak ~4.8 GB) | All of the above |

**Why `--cache-ram 1024 -ctxcp 8` exactly:**
- a six-turn conversation keeps 8 checkpoints of about 0.9 GB, which fit;
- at 512 / 4 they are evicted, and a follow-up question re-reads more than 5,000 tokens (4–5 s slower);
- 1024 / 8 keeps them all and caps the heap.

The working set, including the memory-mapped weights, went from about 17.9 GB to about 8 GB. That fits a 16 GB laptop, which is the target for a Ryzen AI machine.

### Search and API speed

- **Search: 13–125 ms** on the demo brain, including the query embedding.
- **Vectors:** 768-d float32 vectors sit in one numpy matrix; the cosine over all of them takes under 1 ms at this scale.
- **Why not a vector database:**
  - on a 20,000-document corpus, numpy took 0.5 ms per query, against 11 ms for sqlite-vec and 17 ms for LanceDB;
  - no vector database is needed below about 100,000 files.
- **Instant canvas:** the web fires a speculative search when you press enter, so the canvas reacts before the model answers.

### End to end (demo brain)

- A dropped reminder letter: searchable in about 1 s; read, filed and its payment card shown in about 15 s.
- A typed question: first tool call in about 3 s, a median answer in 6.6 s.
- A voice question on the bird: the transcript appears while you speak; the answer was shown and spoken about 8 s after the question.

---

## 6. Search

`papierkram-api/papierkram/search.py`, details in `Papierkram/plan/SEARCH.md`.

1. **Parse** the query:
   - kind words ("photo", "Sprachnotiz");
   - categories;
   - dates ("this month", "Dezember");
   - exact IDs (tax numbers, invoice numbers).
2. **Expand** with a German↔English synonym list (Rechnung ↔ invoice, Speisekarte ↔ menu).
3. **BM25** over SQLite FTS5, with field weights: title, references, entities, keywords, questions, full text.
4. **Dense search** against text, passage, image and audio vectors.
   - Each kind has its own floor, because EmbeddingGemma scores unrelated items 0.45–0.62. The floors are text 0.62, passage 0.67, image 0.66 and audio 0.70, plus a 0.08 margin to the best hit.
5. **Weighted reciprocal rank fusion** (k = 60) merges the lists.
6. **Mode:**
   - `single` when one result clears the floors, or one document holds the exact ID;
   - otherwise `many`;
   - `none` when nothing clears.
   - Each result says why it matched (`bm25:entities`, `image-match`) and where (audio second, PDF page, snippet).

**Why we built it ourselves:** on 30 hand-labelled queries (IDs, DE↔EN, German compound words, typos, meaning) our hybrid put the right file in the **top 3 for 30/30**, first for 26/30, with MRR 0.928.

| Alternative | Top 3 | Score |
|---|--:|---|
| LanceDB hybrid | 29/30 | MRR 0.889 |
| bm25s with a German stemmer | 28/30 | — |
| BM25 alone (any library) | 23–26/30 | — |

LanceDB and bm25s also add about 350 MB of packages.

---

## 7. The agent: chat, tools and voice

**Chat** (`papierkram-web/app/api/chat/route.ts`): the AI SDK's `streamText` runs against the 4B, with these tools:

| Tool | Does |
|---|---|
| `search_files` | Hybrid search. Also searches the user's own words, because small models shorten queries |
| `read_files` | Facts, best passages and linked files for 1–5 files (`/context`) |
| `open_file` | Opens a file with its facts drawer |
| `browse_folder` | A folder of the brain |
| `get_deadlines` | Deadlines across all files |
| `render_canvas` | A generated view from a fixed catalogue of blocks |

**Settings:** temperature 0.2, at most 900 output tokens and 6 steps, with the last step forced to text. The answer language follows the user's words, and the open file's ID is sent along, so "this letter" means the one on screen.

**Voice:**
- **The pipeline:** a WebSocket at `/voice/live?lang=en|de` takes 16 kHz Int16 audio and streams back `partial`, `final` and `done` transcripts from Moonshine. The question then goes to the same chat route with `voice: true`, and the answer is spoken with the system voice.
- **On the desktop bird:**
  - the WebSocket runs in Electron's main process, because the window's strict content security policy blocks it in the page;
  - the microphone is captured with an AudioWorklet that downsamples to 16 kHz;
  - recording stops after 1.4 s of silence;
  - shift-click asks in German.

---

## 8. Interfaces

**Dashboard** (`papierkram-web`, Next.js 16, assistant-ui):
- **Left:** the chat.
- **Right:**
  - "Prepared for you" cards (payment, appointment, letter);
  - summary tiles (files filed, processing, needs review);
  - "Due soon", "Recently filed" and search.

**Desktop bird** (`papierkram-overlay`, Electron):
- a small paper bird that sits on the desktop;
- drop a file on it, or click the mic and ask;
- it shows Tom's suggested questions and opens the dashboard for detail.

**Brand:** the bird logo, paper colours and a red stamp accent, in `Papierkram/design/brand/`.

---

## 9. Privacy and security

- **Network:**
  - every process binds to `127.0.0.1` only;
  - no process calls the internet;
  - the fonts are built into the app, so it is built to work with Wi-Fi off.
- **Storage:**
  - files live as plain folders under `data/brain/`, which is not in git;
  - the extracted fields keep IBANs masked ("IBAN …1234"); the full IBAN is read from the letter only for a payment card;
  - a duplicate upload is detected by sha256 and never stored twice.
- **Desktop bird:** the Electron window has a strict content security policy, and its session permissions allow the microphone only.
- **Test data:**
  - all demo data is invented (`demo-data-expat/`, persona "Tom Mathew");
  - no real person's documents are in the repo.

---

## 10. Running it

```bash
./scripts/up.sh            # start the four model servers once, warm them, start API + web, print status
open http://127.0.0.1:3000/dashboard
./scripts/up.sh status     # ports, models, memory
./scripts/down.sh          # stop everything
./scripts/seed_demo.sh     # ingest demo data
```

Desktop bird:

```bash
cd papierkram-overlay && npm ci --ignore-scripts && node node_modules/electron/install.js && npm start
```

Model weights are expected under `~/Models/hackathon` (about 30 GB on disk; about 4 GB of them loaded). Start scripts and flags are in `papierkram-models/start_*.sh`. Ports, memory and troubleshooting are in `Papierkram/plan/INFRA.md` and `RUNBOOK.md`.

---

## 11. Testing and benchmarks

| What | Where |
|---|---|
| API unit and integration tests (rules, proactive cards, search IDs, voice) | `papierkram-api/tests/` (`uv run pytest`) |
| Chat quality: 6 demo questions × 2 runs, facts that must and must not appear | `scripts/model_bench.py` |
| Server flag sweep: memory, latency, quality per flag | `notes/agy-optimisation-2026-12-11/` |
| Search and embedding benchmark: 30 + 48 labelled queries | `notes/search-bench-2026-12-11/` |
| Extraction accuracy, rules prototype | `notes/fable-index-search-2026-12-11/REPORT.md` |
| Backend language benchmark | `notes/lang-bench-2026-12-11/` |
| Browser walk-throughs of the demo stories | `notes/walk-2026-12-11/`, `notes/qa-2026-12-11-*` |

---

## 12. Limits and next steps

**Limits:**
- **AMD:** not yet run on AMD hardware. The next step is Lemonade on a Ryzen AI laptop: the same API, so only environment variables change.
- **German compound words** are matched through a synonym list ("Nebenkostenabrechnung" vs "Betriebskostenabrechnung"). A compound splitter or a trigram FTS index would fix it; the trigram index was tested and gains +1 first hit in 30.
- **Near-ties between two similar letters** would need a reranker (`Qwen3-Reranker-0.6B`); not tested.
- **Voice answers** run to several sentences, not one.

**Next steps:**
- **More inboxes:** e-mail and a scanner folder.
- **The same engine for offices** whose papers must not leave the room: GP practices and law firms.

---

## 13. Where to find what

| To change… | Edit |
|---|---|
| A model, its flags or port | `papierkram-models/start_*.sh`, then `Papierkram/plan/INFRA.md` |
| What is extracted | `papierkram-api/papierkram/extract.py` (schema, prompts, `normalize`) |
| Date, amount and IBAN checks | `papierkram-api/papierkram/rules.py` |
| Cards and skills | `papierkram-api/papierkram/proactive.py`, `papierkram-api/skills/` |
| How files are read | `papierkram-api/papierkram/media.py` |
| Filing, digest, worker queue | `papierkram-api/papierkram/ingest.py` |
| Ranking, synonyms, floors | `papierkram-api/papierkram/search.py` |
| Tables and vector cache | `papierkram-api/papierkram/store.py` |
| API routes | `papierkram-api/papierkram/api.py` (reference: `Papierkram/plan/API_GUIDE.md`) |
| Chat tools and system prompt | `papierkram-web/app/api/chat/route.ts` |
| Dashboard | `papierkram-web/app/dashboard/`, `components/` |
| Desktop bird and voice | `papierkram-overlay/src/` |

**Other docs:**
- `Papierkram/plan/ARCHITECTURE.md`: processes, flows and routes.
- `HOW_THE_BRAIN_WORKS.md`: the pipeline step by step.
- `SEARCH.md`: search.
- `VERTICALS.md`: the extracted fields.
- `VOICE.md`: voice.
