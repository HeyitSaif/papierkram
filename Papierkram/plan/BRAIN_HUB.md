# Brain hub: how every client uses the models, search, tools and files

**Read this if you build a client** (the web app, the floating assistant, a script) or if you are its AI agent.
Owner: Saif (backend and models). Routes with real responses: [API_GUIDE.md](API_GUIDE.md). Proactive v2 (drafts,
case memory, skills): `notes/v2-brainstorm-2026-12-11/` → v2 plan. Demo stories: [DEMO_EXPAT.md](DEMO_EXPAT.md), [DEMO_PLUS.md](DEMO_PLUS.md).
**What it can do today, tested with real answers and timings:** [EXAMPLES_SUMMARISE_FIND_ORGANISE.md](EXAMPLES_SUMMARISE_FIND_ORGANISE.md) (summarise, find, organise; honest claims; gaps).
**Four real people, step by step (web app, bird, API), tested:** [USE_CASES.md](USE_CASES.md) (expat Blue Card, household bills, patient, law firm).
Status: plan, 11 Dec 2026. ✅ = works today, 🔨 = to build (owner and hours in §8).

## 1. One brain, many clients

```
                 ┌──────────────── Saif's laptop (all models, all files) ────────────────┐
 web app  ──┐    │  :3000 Next  /api/chat = THE agent (tools, prompt, canvas protocol)    │
 (Lily,     │    │        │ tools call ↓                                                   │
  Matteo)   ├──► │  :8765 brain API = THE hub: files, search, deadlines, voice, OCR, …    │
 floating   │    │        ├─ :8080 Qwen3.5-4B   chat, tools, vision (reads screenshots)    │
 assistant ─┤    │        ├─ :8081 Qwen3.5-2B   extraction (20 facts per file)             │
 scripts,   │    │        ├─ :8090 EmbeddingGemma 2  one vector space: text, image, audio │
 playground ┘    │        ├─ :8091 Moonshine    speech to text, live and file             │
                 │        └─ Tesseract OCR, ffmpeg, pdftoppm                               │
                 └────────────────────────────────────────────────────────────────────────┘
```

Rules for every client:
1. **Talk to the hub (:8765) and the agent (/api/chat). Never to a model port.** The ports change; the hub doesn't.
2. **One agent.** The tools and the system prompt live only in `papierkram-web/app/api/chat/route.ts`. The floating
   assistant reuses it (§6). It doesn't write its own agent loop.
3. **The model never changes files by itself.** Reading is automatic. Changing, moving, deleting and sending happen
   when the user clicks a button, and the button calls REST. The agent can only *propose* (v2 drafts).
4. **Test files only:** `demo-data/`, `demo-data-plus/`, `demo-data-expat/`.

## 2. What happens to a file (ingest), and which model does what

| Step | Model / tool | Time | What it stores |
|---|---|---|---|
| Upload or point at a file | — | ms | original copied into `brain/inbox/`, sha256 (duplicates are caught here) |
| Words at once | Tesseract (images, scans), pdftotext (PDFs), Moonshine (audio) | 0.2–2 s | `full_text`, audio `segments` with seconds; the file is **findable by its words within ~1 s** |
| Read the page | Qwen3.5-4B vision (photos, page 1 of scans) | 7–13 s | a clean transcript of the page |
| Understand | Qwen3.5-2B, JSON schema, 20 "verticals" | 4–21 s | title, summary, sender, dates, **deadlines**, money, people, orgs, reference ids, actions, urgency, sensitivity… (`VERTICALS.md`) |
| File it | rules | ms | moved to `brain/<category>/<YYYY-MM>/<date>_<slug>.<ext>` + a `.digest.md` (secrets masked to the last 4) |
| Embed | EmbeddingGemma 2 | 5–140 ms | vectors, below |
| Announce | SSE `/events` | — | `inbox → reading → card → ready` (or `needs_review`) |

**Embeddings: one model, one 768-d space for text, images and audio.** So a typed question can find a photo or a voice
memo, and a screenshot can find the letter it shows.

| Vector (`modality`) | Input | Used for |
|---|---|---|
| `text` | `title: <title> \| text: <summary + keywords + questions + start of text>` | "what is this file about" |
| `chunk` | long texts and audio transcripts in windows (audio keeps `start_s`) | the exact passage, the second to seek to |
| `image` | the image itself | photo ↔ question, screenshot ↔ file |
| `audio` | 30 s windows of the sound | voice memos by their content |
| query (not stored) | `task: search result \| query: <q>`, cached (last 256) | every search |

Stored as float32 in SQLite, held in memory as one matrix per modality: < 1 ms for 5,000 vectors. The model is loaded
once; nothing is embedded at query time except the query (~20 ms).

## 3. Four ways to ask, and which one a screen should use

| Need | Call | Time | LLM? | Use it for |
|---|---|---|---|---|
| **Find** | `GET /search?q=` ✅ | 15–150 ms | no | search box, type-ahead (debounce 250 ms, `limit=8`), "open the bill" |
| **Browse** | `GET /items`, `/browse`, `/recent`, `/categories`, `/facets` ✅ | < 50 ms | no | sidebar, grids, filters, home |
| **Answer once** | `POST /ask` ✅ | 2–8 s | 4B | quick-answer box, the floating assistant's first reply, scripts |
| **Conversation + canvas** | `POST /api/chat` ✅ (AI SDK UI stream) | 2–15 s | 4B + tools | the main chat: multi-turn, opens files, compares, timelines |

How search works inside (detail: [SEARCH.md](SEARCH.md)):
1. **Parse** the words: file type ("photo", "memo", "Rechnung"), dates ("December", "last week"), category. No LLM.
2. **Expand** DE ↔ EN synonyms (menu ↔ Speisekarte, bill ↔ Rechnung).
3. **BM25** over title, reference ids, names, keywords, summary and text (SQLite FTS5), and **dense** (EmbeddingGemma
   cosine over all modalities), side by side.
4. **Fuse** (RRF) and **decide**: `single` (open the file directly), `many` (grid), `none` (empty state with suggestions).
   The UI must follow `mode`. Every card has `why[]` and, for audio and PDFs, `hit` (second or page) so the viewer jumps there.

The rule for clients: **type-ahead uses `/search`; a question uses `/api/chat` (or `/ask`). Never call the LLM for a lookup.**

## 4. Tool calls: what the agent can do

The agent is Qwen3.5-4B with **at most 8 tools** (more and the 4B picks the wrong one; the v2 brainstorm agrees). Up
to 6 steps per question.

| Tool | Calls on the hub | The canvas shows | Status |
|---|---|---|---|
| `search_files {query, kind?, category?, from?, to?}` | `/search` + `/context` of the top hits | viewer (single) / grid (many) / empty state | ✅ |
| `read_files {ids, question}` | `/context` (facts, best passages, linked files) | that file, or a compare view | ✅ |
| `open_file {id}` | `/items/{id}` | viewer + facts drawer | ✅ |
| `browse_folder {path}` | `/browse` | folder | ✅ |
| `get_deadlines {from?, to?}` | `/deadlines` → v2: `/due-soon` (grouped, done ones hidden) | timeline | ✅ / 🔨 switch |
| `render_canvas {title, blocks[]}` | — (ids from earlier results only) | generated view (`DESIGN.md` §6) | ✅ |
| `get_case_memory {case_or_query}` | v2 case memory | case sheet | 🔨 after the hackathon (row 8d) |
| `manage_draft {action: list\|show\|create\|revise, …}` | v2 drafts (never approve / send / discard: those are buttons) | draft card with Approve / Edit / Discard | 🔨 after the hackathon (row 8d) |

**Not tools, on purpose:**
- **Screen context** (§6) is passed *into* the request as context, so the model doesn't spend a step on it.
- **Fixing facts, moving files, trash, export** are buttons in the UI that call `PATCH /items/{id}`, `DELETE /items/{id}`,
  `/trash/*` and `/export` (see API_GUIDE §4b).
- **Transcription and OCR** happen at ingest, or through `/transcribe` and `/ocr` from the UI.

**Canvas protocol (the web app, and the floating assistant's panel):** every tool result is a typed object
(`tool-ui.tsx` maps tool name → view). The model gets a short text version; the UI gets the full cards. So the UI never
parses the model's prose to find a file. It reads the tool result.

**Request flags for `/api/chat`** (✅ = today):
`messages` ✅, `open: {id, title}` (the file on screen, so "this letter" works) ✅, `voice: true` (≤ 2 spoken sentences) ✅,
`client: "bubble"` (short panel answers) ✅, `screen: {screen_id}` (from `/screen/context`, §6) ✅.

## 5. Getting files in: the drop zone, and pointing at files

### 5a. Drop zone (web app and floating assistant) ✅ backend, 🔨 UI
- **Where:** the whole window is a drop target. A full-screen overlay appears on `dragenter` ("Drop to add to your brain").
  The chat composer's paperclip and the floating assistant's bubble also take drops.
- **Folders:** walk `DataTransferItem.webkitGetAsEntry()` recursively; skip `.DS_Store` and hidden files; max 200 files per drop.
- **Upload:** `POST /ingest` (multipart, field `files`, many at once). The answer comes at once: `[{id, status, title, path, duplicate?}]`.
  `duplicate: true` → show "already in your brain" with a link instead of a second card.
- **Progress:** one `EventSource('/events')` for the whole app. Update each card by `id`: `inbox` (grey) → `reading`
  (spinner) → `card` (title and category appear, ~5 s) → `ready` (✓, deadlines found: show them as chips) or `needs_review` (amber).
- **After ready:** if the file has a deadline in the next 14 days, show a toast "Due 15.12: pay 63,08 €". v2 adds the draft here.

### 5b. Point at a file or folder ✅ (built 11 Dec, API_GUIDE §4c)
For files that already sit on the laptop (Downloads, a scanner folder, a case folder), copying bytes through the browser
is slow. Instead:

| Route | Body | Does |
|---|---|---|
| `POST /ingest/path` | `{paths: ["/Users/…/Downloads/Brief.pdf", "/…/Akte_Baufix/"], recursive: true}` | reads the files from disk, **copies** them into the brain (the original is never changed), same pipeline and events as a drop |
| `POST /watch` | `{path, recursive}` | watches a folder: every new file is ingested automatically (scanner output, `~/Downloads`) |
| `GET /watch` / `DELETE /watch/{id}` | | list / stop watches |

**Safety (must-have):** these routes read the laptop's disk, so they answer **only to requests from the laptop itself**.
Requests that come through the ngrok tunnel (they carry `X-Forwarded-For` / `X-Forwarded-Host`) get **403**. Only paths
under allowed roots (env `PAPIERKRAM_ALLOWED_ROOTS`, default: the repo's `demo-data*` folders) are accepted. So
teammates on their laptops use the drop zone; the floating assistant running on Saif's laptop uses `/ingest/path`.

## 6. The floating assistant (v2 frontend, like heyclicky / Goldfish)

A small always-on-top companion that sees what you're looking at. heyclicky reads the screen and answers next to the
cursor; Goldfish drafts replies in your tone. Ours adds what they lack: **it knows your files and keeps everything on the laptop.**

### What it does (MVP for the demo)
1. **Lives on the screen edge** as a bubble. `⌥ Space` (or a click) opens a small panel; `Esc` closes it.
2. **Drop target:** drag a PDF from Mail, a photo from Finder or a whole folder onto the bubble → ingest (§5), progress ring on the bubble.
3. **"What's this?" on any screen:** hotkey → screenshot of the active window → it says what it is, which of your files
   belong to it, and what to do (e.g. a Beitragsservice page open in the browser → "You have a reminder for this:
   63,08 € by 15.12, not paid yet").
4. **Ask by voice:** hold the hotkey and speak (`/voice/live`), release → answer in the panel, spoken aloud.
5. **Nudges:** a badge with the number of things due soon (`/due-soon`), and v2's waiting drafts.
6. **File actions in the panel:** open, reveal in Finder, fix a fact, move, trash (with confirm), export. All REST, all buttons.

### Screen context: the flow ✅ backend (API_GUIDE §4c), 🔨 app
```
hotkey ─► capture active window (excluding the bubble), downscale to ≤ 1600 px
       ─► POST /screen/context  multipart: image, app ("Safari"), title (window title), text? (selection/clipboard)
            hub: Tesseract OCR of the screenshot (~0.3 s)  +  image embedding (~0.15 s)
                 + /search with the OCR'd key words (names, numbers, Aktenzeichen)  +  dense match of the image
            ◄─ {screen_id, screen_text (first 2,000 chars), matches: ItemCard[] (≤ 5), hints: ["Beitragsnummer 492 718 305 matches 2 files"]}
                 in < 1 s, no LLM: the panel shows the matching files at once
       ─► user asks (typed or voice) ─► POST /api/chat {messages, client: "bubble", screen: {screen_id}}
            the agent gets the screen text + matches as context; for layout questions it may look at the
            screenshot with the 4B vision model (~7–13 s, only when asked)
```
- `screen_id` keeps the screenshot **in memory only** for 10 minutes; it is never written to disk unless the user drops it in.
- macOS needs **Screen Recording** permission for the app (and Accessibility only if we read the selected text; MVP: clipboard).
- Don't capture password managers or the bubble itself. Show a small "looking at your screen" dot while capturing.
- The pitch: heyclicky-style help, but the screenshot never leaves the laptop. That's the healthcare and law-firm argument.

### How it's built
- **Electron + TypeScript + React** (rule 11: only Python and TypeScript; Tauri would add Rust). Reuse the web app's
  components for cards and viewers (`papierkram-web/components/canvas/*`), and `@ai-sdk/react` `useChat` against
  `/api/chat` with `body: {client: "bubble", screen}`.
- Electron APIs: `BrowserWindow({alwaysOnTop, transparent, frame: false})`, `globalShortcut`, `desktopCapturer` for the
  window shot, `shell.showItemInFolder` for "reveal", native drag-and-drop on the bubble.
- **Where it points:** on Saif's laptop `http://127.0.0.1:8765` and `http://127.0.0.1:3000`; on a teammate's laptop
  the tunnel URLs (§7). The `/ingest/path` and `/watch` routes only work on Saif's laptop (§5b).
- **Out of scope today:** pointing at pixels on screen (heyclicky's arrow), clicking for the user, always-on recording.

## 7. Connecting from a teammate's laptop

| What | URL |
|---|---|
| Hub (API) | `https://heyitsaif.ngrok.io` (playground `/playground`, docs `/docs`, status `/system`) |
| Agent (`/api/chat`) | runs inside **your own** `npm run dev` with `BRAIN_URL` and `CHAT_BASE_URL` pointing at the hub (API_GUIDE §2) |
| Live voice | `wss://heyitsaif.ngrok.io/voice/live` |

The floating assistant on a teammate's laptop uses its own local Next (`127.0.0.1:3000/api/chat`) for the agent and the
tunnel for the hub. The screenshot then travels through the tunnel to Saif's laptop: acceptable with demo screens
while we build, never in the product (there, everything is on one machine).

## 8. Build list

| # | What | Who | Hours | Needs |
|---|---|---|---|---|
| 1 | ✅ `POST /ingest/path`, `/watch` (+ local-only guard, allowed roots) | Saif | done | — |
| 2 | ✅ `POST /screen/context` (OCR + image vector + facets, `screen_id` cache) | Saif | done | — |
| 3 | ✅ `/api/chat`: `client: "bubble"`, `screen` context (`4f900de`) · `get_deadlines` → `/due-soon` (`d8be1f9`) | Saif | done | 2 |
| 4 | Web drop zone: window overlay, folder walk, upload queue, SSE progress chips, duplicate state, due toast | Lily / Matteo | 2 | ✅ backend |
| 5 | Web type-ahead on `/search`, due-soon panel, facts editing (PATCH), trash/restore | Lily / Matteo | 2 | ✅ backend |
| 6 | Floating assistant MVP: bubble, hotkey, panel with `useChat`, drop target, badge | floating-app builder | 3 | 3, 4 |
| 7 | Floating assistant: "What's this?" screen flow, voice hold-to-talk | floating-app builder | 2 | 2, 3 |
| 8a | ✅ v2 rules pass: relative deadlines, weekdays, amounts, IBAN + payee, paid markers ([V2_PLAN.md](V2_PLAN.md) §3; `rules.py`, `d8be1f9`) | Saif | done | — |
| 8b | ✅ v2 links: same reference id, same fact, org, person, term; reason + linked passage in `/context` (`memory.py`, `d8be1f9`). Links only: no `case_id` yet | Saif | done | 8a |
| 8c | ✅ v2 `drafts` table, `/drafts` + SSE `draft` (`de39b65`); `after_ingest`, real payment and checklist cards, `POST /drafts/rebuild` (`proactive.py`, `25803c8`, tests `5ea2614`). The send-documents letter is mock only | Saif | done | 8a, 8b |
| 8d | v2 chat tools `get_case_memory`, `manage_draft` (list / show / create / revise only); **after the hackathon** | Saif | — | 8c |
| 8e | Card UI in the web app: `DraftCard` variants (payment, checklist, letter), Approve / Dismiss, Today panel, live `draft` events | Lily + Matteo | 2 | mock `/drafts`, then 8c |
| 9 | Demo script with the expat story: the **draft is the centre** and runs in the web app alone (drop → card → letter); "What's this?" in the bubble is an optional 15-second beat | Gökhan | 1 | 4, 8c (start now on the mock) |

Every contract change goes into `API_GUIDE.md` (routes) or `ARCHITECTURE.md` (tools, `ItemCard`) **before** the code
(`AGENTS.md` rule 2). Test with `demo-data-expat/` on a second brain (`:8766`) before touching the shared one.
