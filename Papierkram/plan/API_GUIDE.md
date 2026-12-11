# API guide for the frontend team and its AI agents

**Big picture first:** [BRAIN_HUB.md](BRAIN_HUB.md) (how tools, embeddings, search, the drop zone and the floating assistant fit together). This page is the route reference.

**Read this first** if you build UI (Lily, Matteo) or test use cases (Gökhan), or if you are an AI agent working for them.
Owner: Saif (backend and models). Last checked: 2026-12-11 against the running stack.

All models run on **Saif's laptop**. You don't install any model. You build the UI on your laptop and call Saif's laptop
through **one public URL** (an ngrok tunnel). There is **no login and no API key**: the brain behind the URL holds
**demo data only** (`demo-data/`, `demo-data-plus/`). Never upload real personal files to it.

## 1. Get the URL and check it

**`$API` = `https://heyitsaif.ngrok.io`** (Saif's reserved ngrok domain, so it doesn't change between restarts). Saif opens it with `NGROK_URL=heyitsaif.ngrok.io ./scripts/share.sh`. Below it is called **`$API`**.

| Open | What you see |
|---|---|
| `$API/playground` | A test page that calls every route: status, search, chat, upload, transcribe, microphone, live transcript, OCR, deadlines. Its source, `papierkram-api/papierkram/playground.html`, is the reference client: copy from it. |
| `$API/docs` | OpenAPI (Swagger) for every route, with "Try it out" |
| `$API/system` | JSON: every model up or down |

ngrok's free plan shows a "You are about to visit…" page to browsers once. Click "Visit site". In `fetch()` calls, send the
header `ngrok-skip-browser-warning: 1` (CORS allows it). Server-side calls from Next.js don't need it.

If `$API/system` doesn't answer, Saif's laptop is asleep or the tunnel is closed: ask him. The URL changes each time the
tunnel restarts unless Saif uses a reserved domain.

## 2. Run the web app on your laptop against Saif's models

```bash
git pull --rebase origin frontend        # or main, see TEAM.md
cd papierkram-web
cp .env.example .env.local
```

In `.env.local`, set the two URLs to `$API`:

```
BRAIN_URL=https://xxxx.ngrok-free.app
CHAT_BASE_URL=https://xxxx.ngrok-free.app/v1
CHAT_MODEL=qwen3.5-4b
NEXT_TELEMETRY_DISABLED=1
```

```bash
npm install
npm run dev        # http://127.0.0.1:3000
```

How it fits together: your browser talks only to your Next server (`/api/chat`, `/api/brain/*`). The Next server calls
`$API`. So most UI code never sees the ngrok URL. The one exception is the live-voice WebSocket (§5), which the browser
opens straight to `$API`.

## 3. Everything is on one port

| Path on `$API` | What it is | Runs where (Saif's laptop) |
|---|---|---|
| `/v1/*` | Chat + vision model, **OpenAI-compatible**, streaming (Qwen3.5-4B, ~50 tokens/s) | llama-server :8080 |
| `/search`, `/items/*`, `/ingest`, `/events`, `/deadlines`, `/context`, `/browse`, `/recent`, `/stats` | The brain API: files, search, facts | FastAPI :8765 |
| `/transcribe` | Speech to text for an audio file (German + English, ~1.5 s for 30 s of audio) | Moonshine on :8091 |
| `/voice/live` | WebSocket: live transcript while you speak, see §5 | :8765 → Moonshine streaming on :8091 |
| `/voice/save` | Save a voice conversation as a searchable note, see §5 | brain API |
| `/ocr` | Text from a photo, scan or PDF (Tesseract, ~0.3 s a page) | CPU |
| `/embed` | 768-d vectors (EmbeddingGemma 2) | llama-server :8090 |
| `/models/{chat,extract,embed,stt}/*` | Raw pass-through to one model server. Use only when nothing above fits | :8080 :8081 :8090 :8091 |
| `/system` | Health of all of the above + the public URL | |

## 4. Routes with real responses

### Status: `GET /system`
```json
{"ok": true, "public_url": "https://xxxx.ngrok-free.app", "auth": "none (demo data only)",
 "models": [{"name": "chat", "role": "chat, tools, vision (Qwen3.5-4B Q4_K_M + MTP)", "port": 8080, "ok": true, "ms": 14},
            {"name": "extract", "...": "..."}, {"name": "embed", "...": "..."},
            {"name": "stt", "port": 8091, "ok": true, "loaded": ["de", "en"]}],
 "helpers": [{"name": "ocr", "ok": true, "langs": "eng"}, {"name": "ffmpeg", "ok": true}, {"name": "pdftoppm", "ok": true}]}
```
Use it for the status dots in the top bar. Polling every 10 s is fine.

### Search: `GET /search?q=Stromrechnung`
Returns `{query, parsed, mode, reason, results: ItemCard[], took_ms}`. `mode` is `single` (open the file), `many` (show a grid) or `none` (empty state).
An **ItemCard**, the object every view gets:
```json
{"id": "f_8ud5e", "title": "Electricity Bill", "summary": "This document is an invoice for electricity … due on December 20, 2026.",
 "kind": "pdf", "mime": "application/pdf", "category": "bills", "doc_date": "2026-12-01",
 "path": "brain/bills/2026-12/2026-12-01_electricity-bill.pdf", "name": "2026-12-01_rechnung_stromwerk.pdf",
 "thumb_url": "/items/f_8ud5e/thumb", "file_url": "/items/f_8ud5e/file",
 "score": 0.041, "why": ["bm25:keywords", "text-match"], "status": "ready", "urgency": "low", "sensitivity": "personal", "duration_s": null}
```
`thumb_url` and `file_url` are paths: prefix them with `/api/brain` (inside the web app) or `$API` (outside it).
`kind`: `image | pdf | audio | video | text | email | other`. `category`: `letters, bills, contracts, ids, health, tax, work, meetings, food, travel, home, receipts, photos, notes, other`.

### One file: `GET /items/{id}`
The card plus `verticals` (the facts drawer), `full_text`, `segments` (audio: `[{start_s, end_s, text}]`, for click-to-seek),
`related`, `pages`, `width`, `height`. Example `verticals`:
```json
{"sender": "Stromwerk Berlin GmbH", "deadlines": [{"date": "2026-12-20", "what": "Payment deadline"}],
 "money": [{"amount": 89.9, "currency": "EUR", "what": "Total bill amount"}], "people": ["Max Mustermann"],
 "orgs": ["Stromwerk Berlin GmbH"], "reference_ids": ["RE-2026-11-0042"], "actions": ["Due 20.12.2026 via Direct Debit"],
 "urgency": "low", "sensitivity": "personal", "language": ["German"], "questions": ["What is the total amount due …?"]}
```
Since v2 the `verticals` are checked by code (rules pass, [HOW_THE_BRAIN_WORKS.md](HOW_THE_BRAIN_WORKS.md) step 5b): `deadlines[]` rows carry `source: "text" | "rule"` (and `basis` for a
computed date), `money[0]` with `source: "rule"` is the amount due, and `paid` holds the words that say a bill is paid.
`related` is up to 10 ItemCards of the linked files (§4e).
`GET /items/{id}/file` serves the original and supports Range requests, so `<audio src>` can seek.
`GET /items/{id}/thumb` returns a JPEG (image, PDF page 1, or audio waveform).

### Upload: `POST /ingest` (multipart, field `files`, several allowed)
Answers at once with `[{id, status, title, path, duplicate?}]`. The file is then read in the background (5–25 s). Follow it on
**`GET /events`** (Server-Sent Events). Each message is `{id, status, title, category, kind, summary?}`, and `status` goes
`inbox → reading → card → ready` (or `needs_review` on failure). Refresh the card when you see `ready`.

### Deadlines: `GET /deadlines?from=2026-12-01&to=2026-12-31`
`{from, to, events: [{date, label, who, id, urgency, item: ItemCard}]}`, sorted by date. This drives the timeline view.

### Context for chat answers: `GET /context?ids=f_a,f_b&q=…`
For 1–5 ids: card, facts, text (or the best passages for `q`) and linked files. The chat tool `read_files` uses it.

### Also there
`GET /health` (API up; `GET /voice/health` for speech), `GET /browse?path=brain/bills` (folders + cards), `GET /recent?limit=24` (home), `GET /stats` (counts),
`GET /items/{id}/digest` (markdown digest), `POST /items/{id}/reingest`.

### Chat model directly: `POST /v1/chat/completions`
Standard OpenAI API, so any OpenAI or AI SDK client works:
```ts
import { createOpenAICompatible } from "@ai-sdk/openai-compatible";
const llama = createOpenAICompatible({ name: "llama", baseURL: process.env.CHAT_BASE_URL! });   // $API/v1
const result = streamText({ model: llama.chatModel("qwen3.5-4b"), messages, tools });
```
Images: send `{"type": "image_url", "image_url": {"url": "data:image/png;base64,…"}}` in a user message (the model reads letters and photos).
**The app's chat is not this route.** The app's chat is `POST /api/chat` in papierkram-web, which adds the system prompt and the tools
(`search_files`, `read_files`, `open_file`, `browse_folder`, `get_deadlines`, `render_canvas`; see `ARCHITECTURE.md` §6).
Tool results drive the canvas.

### Transcribe a file or a recording: `POST /transcribe` (multipart `file`, optional `lang` = `auto|de|en`)
Accepts m4a, mp3, wav, and the webm/ogg that `MediaRecorder` makes.
```json
{"lang": "de", "text": "Kurze Notiz für mich. Erst die Einkaufsliste …", "duration_s": 34.08, "took_s": 1.57,
 "segments": [{"start_s": 0.0, "end_s": 10.05, "text": "Kurze Notiz für mich. Erst die Einkaufsliste, …"}]}
```
This is the **push-to-talk** path, and it works today: record with `MediaRecorder`, post the blob when the user lets go, and put `text` in the composer.

### OCR: `POST /ocr` (multipart `file`: image or PDF)
`{"kind": "image", "text": "Finanzamt Berlin-Mitte …", "info": {"engine": "tesseract", "langs": "eng", "s": 0.26}}`.
For a PDF it returns `pages[]`, `text` and `text_layer` (empty for a pure scan). You rarely need it: `/ingest` already runs OCR.

### Embeddings: `POST /embed` `{"texts": ["Stromrechnung"], "as": "query"}`
`{"dim": 768, "as": "query", "vectors": [[…768 floats…]]}`. Use `"as": "document"` for stored text. Search already does this; the route is for experiments.

## 4b. More routes for the UI (`papierkram/manage.py`)

All tested on a copy of the demo brain. Every one is in `$API/docs` with "Try it out".

| Method + route | Body / params | Returns | For which screen |
|---|---|---|---|
| `GET /items` | `category, kind, status, q, from, to, sort=date\|date_asc\|added\|title, limit≤200, offset` | `{total, limit, offset, items: ItemCard[]}` | Tables, grids, paging, filters. `q` is a simple title filter; use `/search` for real search |
| `PATCH /items/{id}` | JSON, any of `title, summary, category, doc_date, urgency (low\|medium\|high), deadlines: [{date, what}]` | `{changed, item}` | "Edit facts" in the facts drawer. A new category moves the file into that folder |
| `DELETE /items/{id}` | | `{trashed: {id, name, title, …}}` | Delete button. Goes to `brain/.trash/`, **nothing is deleted for good** |
| `GET /trash` | | `{items: [{id, title, name, trashed_at, …}]}` | Trash view |
| `POST /trash/{id}/restore` | | `{restored: {id, status, …}}` | Undo. The file is read again and gets a **new id**; watch `/events` |
| `POST /items/{id}/deadlines/done` | `{date, what?, done: true}` | `{id, deadlines: [{date, what, done}]}` | Tick off a deadline (`done: false` to undo). Done deadlines leave `/due-soon` and the calendar |
| `GET /items/{id}/text` | | plain text | Copy text, the text tab of a viewer |
| `GET /categories` | | `{categories: [{name, count, from, to, kinds, path}]}` | Sidebar, home tiles (all 15, empty ones with count 0) |
| `GET /facets?facet=` | `sender\|people\|orgs\|places\|ref\|money`, `limit` | `{values: [{value, count, ids}]}` | Filter chips: "Finanzamt (2)", people, reference numbers |
| `GET /due-soon` | `days=14, overdue_days=60, today=YYYY-MM-DD, advice=0\|1` | `{today, counts, groups: {overdue, today, next_7_days, later}, advice?}`. Each event: `date, label, who, id, urgency, money, refs, days_left, item, also` | "What needs doing" panel. Paid bills, superseded dates and ticked-off rows are left out; one row per matter, the other files in `also` (§4f). `money` is the amount due (`"63,08 EUR"`). `advice=1` adds ≤ 6 tips from the chat model (~5 s) |
| `GET /deadlines.ics` | | iCalendar | "Add to calendar": subscribe to `$API/deadlines.ics` in Apple/Google/Outlook Calendar |
| `POST /ask` | `{question, ids?, stream?, max_tokens?}` | `{answer, sources: ItemCard[], search, tokens_per_s}`; with `stream: true` an SSE stream: first `event: sources`, then OpenAI chunks | One-shot answer without the Next chat route: search widgets, quick-ask box, tests. Answers in the question's language and names the files. "What do I have to pay / what is due" reads the due list, not search: `search.mode: "due"` (§4f) |
| `POST /describe` | multipart `file` (image) | `{text, width, height, info}` | "What is this?" on a photo before filing (~10 s). Nothing is filed |
| `GET /export?ids=a,b` | ≤ 200 ids | ZIP: originals + digests under their brain paths + `index.json` | "Download selected", hand-off to an advisor |

Live updates: `/events` also sends `status: "updated"` (after PATCH) and `status: "trashed"` (after DELETE). Refresh or remove that card.

## 4c. Desktop routes: point at files, watched folders, screen context (`local.py`, `screen.py`)

Tested 11 Dec on the expat demo brain. Design and flow: [BRAIN_HUB.md](BRAIN_HUB.md) §5b and §6.

| Method + route | Body | Returns | Notes |
|---|---|---|---|
| `POST /ingest/path` | `{"paths": ["/abs/file.pdf", "/abs/folder"], "recursive": true}` | `{accepted: [{path, id, status, duplicate?}], skipped, missing}` | **Laptop only.** Copies the files into the brain (the original stays untouched); same `/events` as a drop. ≤ 500 files, ≤ 200 MB each, hidden files skipped |
| `POST /watch` | `{"path": "/abs/folder", "recursive": true, "existing": true}` | `{watch: {id, path, ingested, last}}` | **Laptop only.** Polls every 3 s; a file is ingested once its size stops changing (scanner, download). Survives API restarts |
| `GET /watch` · `DELETE /watch/{id}` | | watches + allowed roots · the stopped watch | **Laptop only** |
| `POST /screen/context` | multipart `image` (PNG/JPEG of the active window), `app?`, `title?`, `text?` (selection) | `{screen_id, screen_text, matches: ItemCard[≤5], hints: [...], took_ms}` | No LLM, 0.8–1.8 s. Matches by shared reference numbers/senders (strongest), the screen text's vector and the screenshot's own vector. Kept **in memory 10 min**, never on disk |
| `GET /screen/{id}` · `GET /screen/{id}/image` | | the same without the image · the JPEG | For the chat route; image for the vision model |

**Laptop only** means: called on Saif's laptop itself (`127.0.0.1`). Through the tunnel these routes answer **403**, so nobody with
the link can read the disk. Only folders under `PAPIERKRAM_ALLOWED_ROOTS` are read (default: `demo-data*`).

**Chat with the floating assistant:** `POST /api/chat` takes two more fields:
- `client: "bubble"` → panel answers (≤ 3 sentences or 4 bullets, ≤ 500 tokens);
- `screen: {screen_id}` → the screen's text, hints and matching files go into the user's turn, so "what is this?" works.
  Example: a browser showing "Beitragsnummer 492 718 305" → `read_files` on the reminder and the registration → "Pay 63,08 € by 15.12…".

## 4d. Proactive cards (drafts, `drafts.py`): **the contract for the card UI**

A card is a due thing with the work already done: "Pay 63,08 € to the Beitragsservice by 15.12", a checklist, a reply letter.
Plan: [V2_PLAN.md](V2_PLAN.md). Type: `DraftCard` in `papierkram-web/lib/brain.ts`. **Build the UI now against `?mock=1`**;
real cards appear in the same shape as the backend makes them.

| Method + route | Body | Returns |
|---|---|---|
| `GET /drafts?status=open` | `open` (ready, blocked, stale) · `all` · one status | `{drafts: DraftCard[]}`, soonest first |
| `GET /drafts?mock=1` | | three fixed expat cards: payment (ready), Blue Card checklist (ready), insurer letter (blocked: photo missing) |
| `GET /drafts/{id}` | | one card |
| `PATCH /drafts/{id}` | `{body?, slots?}` | the card; the user's edit is kept, a later rewrite never overwrites it |
| `POST /drafts/{id}/approve` · `/dismiss` | | the card; approve also ticks the file's deadline on that date |
| `GET /drafts/{id}/ics` | | one calendar event (reminder 3 days before) |
| `GET /drafts/{id}/epc` | | payment cards with a valid IBAN: the GiroCode (EPC QR) text, version 002, `text/plain`; any QR library turns it into the banking-app code |
| `GET /drafts/{id}/letter` | | letter cards: the German letter as a `.txt` download |
| `GET /drafts/{id}/print` | | any card as a printable HTML page with a "Print / save as PDF" button |
| `POST /drafts` | `{item_id, skill?}` | builds the card(s) for one file now; `422` when no skill applies |
| `POST /drafts/rebuild?today=YYYY-MM-DD` | | relinks all files and rebuilds every card (as of `today`, default the real date) |
| `GET /items/{id}/memory` | | case memory for one file: summary, facts, linked files with the reason, open deadlines, cards |
| `GET /skills` · `POST /skills/reload` | | the skills found in `papierkram-api/skills/*/SKILL.md` (`builder: true` when code builds its cards); reload after editing a SKILL.md |
| `POST /drafts/mock/emit` | | sends the three mock cards as live events, to test your listener |

**Live updates:** `/events` sends cards as a **named** event. Existing upload progress stays on `es.onmessage`:
```ts
const es = new EventSource(`${API}/events`);
es.addEventListener("draft", (e) => upsertCard(JSON.parse((e as MessageEvent).data) as DraftCard));
```

**Card rules for the UI:**
- `status: "blocked"` → still show it, with the failed `checks[]` in amber (e.g. "passport photo missing"). Never hide it.
- Buttons call REST: Approve, Edit (PATCH `body`), Dismiss, "Ask about this" (open the chat with `open: {id: item_id}`).
  Nothing is sent or paid by itself.
- By `skill`: `pay-invoice` shows `slots` (payee, IBAN, amount, reference) with copy buttons; `appointment-checklist`
  shows `checklist` (have ✓ / partial / bring / missing); `reply-letter` shows `body` (German) with `gloss` (English) under it.
- `sources[]` are the "why" links (open the file); `quote` is the line that proves it.
- 360 px wide, so the floating assistant can reuse the same component.

### Real cards (v2 8c, `proactive.py`, since `25803c8`)

`GET /drafts` now returns cards the backend builds from the brain. Code builds them, not the model: every number on a card
is written in one of the files. `?mock=1` still returns the three fixed cards. How the pieces fit:
[HOW_THE_BRAIN_WORKS.md](HOW_THE_BRAIN_WORKS.md).

| `skill` | Built when the file has | `slots` | `checks[].name` | `outputs` |
|---|---|---|---|---|
| `pay-invoice` | an amount due (rules), payment words ("überweisen", "Zahlungserinnerung", "amount due"…), an open deadline, no paid marker, no newer letter with the same reference number; and it is not a bank statement | `payee`, `iban` (in groups of 4, or `null`), `amount` (number), `currency: "EUR"`, `reference`, `due` | `iban_mod97` (or `iban_present: false` when the letter has none), `sum_matches` (only when two amounts in the letter add up to the amount due), `not_paid` (only when a linked bank statement dated on or after the bill exists), `due_in_future` | `copy`, `ics`, `epc` (only with a valid IBAN; `GET /drafts/{id}/epc`) |
| `appointment-checklist` | "Termin: <date>, <time> Uhr" in the future, and a list under "Bitte bringen Sie… / folgende Unterlagen / please bring" | `date`, `time`, `place`, `organisation`, `fee` | `due_in_future`, `weekday_matches` (when the letter names the weekday) | `ics`, `pdf` |
| `reply-letter` | **mock only**: the backend does not build it yet | | | |

More fields:
- `draft_id` is `d_<item_id>_pay` or `d_<item_id>_checklist`. It stays the same when the card is refreshed, so upsert by it.
- `urgency`: `overdue` (payment date passed), `high` (≤ 7 days), `low`.
- `sources[0]` is the file the card is about, with `quote`: the amount line of a bill or the "Termin:" line. A payment card adds
  up to two linked files with their `why` ("same reference 492 718 305") and the line that shows it.
- `checklist[]` (checklist card): `{label, state, item_id?, note}`. `state` is `have` (the file is in the brain), `partial`
  (`note: "1 of 3 in your brain"`), `bring` (originals such as a passport) or `missing`.

| `status` | Meaning | Set by |
|---|---|---|
| `ready` | all checks that block pass | the backend |
| `blocked` | `iban_mod97` failed, or `not_paid` found a possible payment in the statement: show the failed check in amber | the backend |
| `approved` | the user approved it; the file's deadline on the card's `due` date is ticked off | `POST /drafts/{id}/approve` |
| `dismissed` | the user dismissed it | `POST /drafts/{id}/dismiss` |
| `stale` | counted as open by `?status=open`, but nothing sets it yet | — |

A passed date does not block a card: it shows `urgency: "overdue"` and `due_in_future: false`.

**When cards refresh:**
- After each file is read in, before its `ready` event: the cards of the new file, of the files linked to it, and every open
  card. A bank statement arriving can turn a payment card `blocked`; a payslip arriving can tick a checklist item.
- At API start, for brains read in before this code existed.
- On `POST /drafts/rebuild?today=YYYY-MM-DD` (links and every card now; `today` is optional, for a demo date). Returns
  `{ok, changed, drafts, mock}`.
- A card goes out as an `event: draft` only when its content changed. A card the user edited (PATCH) keeps the user's body and
  slots; an approved or dismissed card is never reopened.
- The backend never deletes a card. If its conditions go away (for example a newer letter now carries the amount), the card
  keeps its last state. Dismiss it in the UI. Known case: when the expat files arrive in date order, the Rundfunk
  registration keeps an overdue "Pay 55,08 €" card next to the reminder's "Pay 63,08 €" card (reported to Saif's session).

**Tried on a scratch brain** (all of `demo-data-expat/` read in through `POST /ingest/path`, 11 Dec, on `127.0.0.1:8772`):
```bash
curl -s "$API/drafts"                  # open cards, soonest first
curl -s -X POST "$API/drafts/rebuild?today=2026-12-11"
```
The payment card for the Beitragsservice reminder, shortened:
```json
{"draft_id": "d_f_9wwcu_pay", "item_id": "f_9wwcu", "case_id": null, "skill": "pay-invoice", "status": "ready",
 "title": "Pay 63,08 € to Beitragsservice",
 "why": "\"Beitragsservice payment reminder\" of 10.11.2026. Linked to \"Rundfunkbeitrag: Anmeldung Ihrer Wohnung\" (same reference 492718305).",
 "due": "2026-12-15", "urgency": "high",
 "slots": {"payee": "Beitragsservice", "iban": "DE72 0909 0027 0049 2718 30", "amount": 63.08, "currency": "EUR",
           "reference": "492718305", "due": "2026-12-15"},
 "checks": [{"name": "iban_mod97", "ok": true}, {"name": "sum_matches", "ok": true, "note": "8,00 + 55,08 = 63,08"},
            {"name": "not_paid", "ok": true,
             "note": "No payment to Beitragsservice in your statement \"Spreebank Account Statement November 2026\"."},
            {"name": "due_in_future", "ok": true}],
 "sources": [{"item_id": "f_9wwcu", "title": "Beitragsservice payment reminder", "why": "the payment request",
              "quote": "Bitte überweisen Sie 63,08 Euro bis spätestens 15.12.2026."},
             {"item_id": "f_6wac6", "title": "Rundfunkbeitrag: Anmeldung Ihrer Wohnung",
              "why": "same reference 492718305; same org Beitragsservice; same term Beitragsservice",
              "quote": "Beitragsnummer: 492 718 305"}],
 "outputs": ["copy", "ics", "epc"]}
```
The checklist card for the Blue Card invitation, shortened:
```json
{"draft_id": "d_f_b8u9t_checklist", "skill": "appointment-checklist", "status": "ready",
 "title": "Appointment 12.01.2027: 4 of 7 documents ready", "due": "2027-01-12", "urgency": "low",
 "slots": {"date": "2027-01-12", "time": "09:30", "place": "Raum 214, Friedrich-Krause-Ufer 24, 13353 Berlin",
           "organisation": "Landesamt für Einwanderung Berlin", "fee": "100,00 Euro"},
 "checklist": [{"label": "gültiger Reisepass", "state": "bring", "note": "bring the original"},
               {"label": "ein aktuelles biometrisches Passfoto", "state": "missing",
                "note": "not in your brain; \"Krankenkasse Spree: Request for Income Proof\" asks for one too by 18.12."},
               {"label": "Arbeitsvertrag", "state": "have", "item_id": "f_d5rq6", "note": "Employment Agreement (Excerpt)"},
               {"label": "die letzten drei Gehaltsabrechnungen", "state": "partial", "item_id": "f_mqii6",
                "note": "1 of 3 in your brain"},
               "… 3 more with state have"],
 "checks": [{"name": "due_in_future", "ok": true}, {"name": "weekday_matches", "ok": true}],
 "sources": [{"item_id": "f_b8u9t", "why": "the invitation", "quote": "Termin: Dienstag, 12.01.2027, 09:30 Uhr, Raum 214"}],
 "outputs": ["ics", "pdf"]}
```

## 4e. Linked files (`memory.py`)

The brain links two files when they share something rare: the same reference number (also IBANs), the same fact under
different labels ("Religion: rk" = "KiSt-Merkmal: rk"), the same organisation, the same person, or a rare topic word
("Kirchensteuer"). The owner's own name links nothing. Links are recomputed after every file and at start; no model is involved.

| Where | What you get |
|---|---|
| `GET /items/{id}` → `related` | up to 10 ItemCards of the linked files. **No reason here**, and not sorted by strength: use `/context` for the reason. A file with no links falls back to the old "any shared sender, person, org or reference" list |
| `GET /context?ids=…&q=…` → `files[].related` | up to 5 `{id, title, category, doc_date, why, weight, passage}`, strongest first. `why`: every reason, e.g. `"same reference 492 718 305; same term Rundfunkbeitrag"`. `passage`: the line in the linked file that shows the strongest reason |
| `POST /ask`, the chat's `read_files` | the same links with reason and line, given to the model so it can say why files belong together |

**Tried on the scratch brain** (the Beitragsservice reminder):
```bash
curl -s "$API/context?ids=f_9wwcu" | jq '.files[0].related'
```
```json
[{"id": "f_6wac6", "title": "Rundfunkbeitrag: Anmeldung Ihrer Wohnung", "category": "tax", "doc_date": "2026-10-05",
  "why": "same reference 492718305; same org Beitragsservice; same term Beitragsservice", "weight": 9.38,
  "passage": "Beitragsnummer: 492 718 305"}]
```
`curl -s "$API/items/f_9wwcu" | jq '.related'` lists the same file as an ItemCard, with `why: []` (that `why` is the
search field of every ItemCard, not the link's reason).

## 4f. "What do I have to pay?": due questions in `/ask`

`POST /ask` without `ids` sends a question about what is due **to the open-deadline list instead of search**. The answer
then has `search: {"mode": "due", "reason": "<n> open deadlines"}`, and `sources` are the ItemCards of up to 8 rows.
- **Goes to the due list:** pay, zahlen, überweisen, due, fällig, overdue, überfällig, deadline, Frist, "what do I have to
  do", "was muss ich", to-do, "before Christmas", this week, next week, this month, "next 3 weeks".
- **Goes to search:** the same words in the past tense or as a check: "did I", "have I", "habe ich", "already", "schon"
  ("Did I pay the Rundfunkbeitrag?" needs the bank statement, not the list).
- **How far ahead:** "before Christmas" → 24.12, "this week", "next week", "this month", "next N days/weeks"; otherwise 30 days.
  Overdue rows up to 60 days back are always in.
- **What the list leaves out:** bills with a paid marker, the old date of a bill a newer reminder replaces, rows already
  ticked off. The same date from several files of one matter is one row (the others in `also`). Amounts are the amount due
  from the rules, so the model does not pin one file's amount on every row.
- `/ask` uses the real date. To show a demo date, read `GET /due-soon?today=…` instead.
- `sources` has one ItemCard per row, so a file with two dates appears twice.

**Tried on the scratch brain** (11 Dec):
```bash
curl -s -X POST "$API/ask" -H 'content-type: application/json' -d '{"question": "What do I have to pay before Christmas?"}'
```
```json
{"search": {"mode": "due", "reason": "5 open deadlines"},
 "sources": ["Beitragsservice payment reminder", "Heating repair and water pipe inspection notice", "…"],
 "answer": "You have one payment due before Christmas: 2026-12-15 (4 days from now), 63,08 EUR, Beitragsservice payment reminder."}
```
(`sources` shortened to titles; the real `answer` is a short bullet list with the same facts.) The same list through `/due-soon`:
```bash
curl -s "$API/due-soon?days=30&today=2026-12-11" | jq '.groups.next_7_days[] | {date, label, money, also: [.also[].title]}'
```
Five rows: the Beitragsservice payment (15.12, `"63,08 EUR"`), the key hand-over (15.12), the heating repair (16.12), the
plumber (16.12, from the voice memo), and the insurer's request (18.12, `also`: the voice memo that mentions it). The
registration's overdue 15.10 date is not there: the reminder supersedes it. The moving invoice is not there either: it says
"per Karte erhalten", so it is paid.

`"Did I pay the Rundfunkbeitrag?"` goes to search (`search.mode: "many"`) and answers "No" from the reminder and the
registration. The bank statement is not in its top 3 files yet, so the answer rests on the reminder, not on the bookings.

The chat route's `get_deadlines` tool reads `/due-soon` the same way.

## 5. Voice: live transcript, live chat, voice-only mode

Product spec and the exact message contract: [VOICE.md](VOICE.md). Backend: done and tested (11 Dec, 13:55). UI: Lily and Matteo.

| UI mode | Backend you call | Ready? |
|---|---|---|
| **Push-to-talk** (hold mic, text appears when you let go) | `POST /transcribe` | **Yes, today** |
| **Live transcript** (words appear while you speak) | WebSocket `/voice/live?lang=de|en` | **Yes**: try it on `/playground` section 6 (first words after ~0.8 s, also through ngrok) |
| **Live chat** (transcript → chat → answer streams + canvas opens) | `done.text` from the socket → `POST /api/chat` | The chat part works today |
| **Voice-only mode** (answer spoken aloud, barge-in) | `POST /api/chat` with `"voice": true` (short spoken-style answer) + browser `speechSynthesis` (voices Anna for German, Samantha for English, offline) | **Yes** (pull main): 1–2 plain spoken sentences, no markdown; `speechSynthesis` needs no backend |

WebSocket contract in short (full version in VOICE.md):
- Browser → server: binary frames of **16 kHz mono Int16 little-endian PCM**, ~200 ms each, then `{"type":"end"}`.
- Server → browser: `{"type":"ready",…}` first, then `{"type":"partial","line":3,"text":"…"}` (grey, still changing),
  `{"type":"final","line":3,"text":"…","start_s":4.1,"end_s":6.8}` (ink, once per line), then `{"type":"done","text":"…","lines":[…]}`
  and `ready` again (same socket, next turn), or `{"type":"error","message":"…"}`. `line` is 0, 1, 2 …: key lines by it.
- Save the conversation: `POST /voice/save {"title":"…","lang":"de","lines":[{"speaker":"Du","text":"…"},…]}` → the new note's card.
- URL from the browser: `$API` with `https` → `wss`, e.g. `wss://xxxx.ngrok-free.app/voice/live?lang=de`.
  The Next server can't proxy a WebSocket, so the browser connects to `$API` directly. Put the URL in `NEXT_PUBLIC_VOICE_URL`.
- Mic capture: copy the `AudioWorklet` (48 kHz → 16 kHz Int16) and `toggleLive()` from `playground.html`. They are ~40 lines and tested against this contract.
- `getUserMedia` needs a secure origin: `http://127.0.0.1:3000` and `https://…ngrok…` both count.

## 6. Rules for you and your AI agent

1. **Don't change the backend contract on your own.** Need a field or route? Ask Saif, or write it into `ARCHITECTURE.md` /
   `VOICE.md` first (rule 2 in `AGENTS.md`). Never edit `papierkram-api/` or `papierkram-models/`.
2. **Test data only.** Upload only files from `demo-data/`, `demo-data-plus/` or files the scripts make. The URL is open to anyone who has it.
3. **Git** (`AGENTS.md` §Git): pull before each task, commit each working step, push right after, stage only your own files, never force-push.
4. Uploads go into the shared demo brain that everyone sees. Upload the demo set once (Saif usually has it loaded already). Don't fill it with copies.
5. If a model answers slowly, someone else may be using it (2 chat slots on one laptop). Retry before reporting a bug.
6. Report a backend problem with: the route, what you sent, what came back, and the time. Saif reads `/tmp/papierkram-api.log`.

## 7. For Saif: start, stop, check

```bash
./scripts/share.sh          # load all models once, start the API, open the tunnel, print the URL to send
./scripts/share.sh stop     # close the tunnel (models keep running)
./scripts/up.sh status      # ports, models, RAM
```
Before sharing, check `/stats`: the brain must hold demo data only. Add `NGROK_URL=<reserved-domain>` so the URL stays fixed,
and `NGROK_BASIC_AUTH=user:pass` if you want a password after all.
