# Papierkram — the full plan

**Update when:** a time, owner, task or decision below changes.
**Last verified:** 2026-12-11 12:35. The app runs end to end on the demo Mac; every "works" below was tested today. The demo conversation passes 5/5 (`python3 scripts/demo_check.py`).

**Read in this order:** this page → [RUNBOOK.md](RUNBOOK.md) (commands) → your role's pages: [ARCHITECTURE.md](ARCHITECTURE.md), [DESIGN.md](DESIGN.md), [SEARCH.md](SEARCH.md), [VERTICALS.md](VERTICALS.md), [INFRA.md](INFRA.md), [DEMO.md](DEMO.md), [RULES.md](RULES.md). **Submission: [PITCH.md](PITCH.md)** (2-minute video + PDF).

Event: **LOCAL HACK**, Copernicus Berlin × AMD, Fri 11 Dec 2026. Hacking until 17:00, demos 17:15, awards 19:00. Team of 4.

## 1. What we build, and why

**Papierkram: your paperwork, understood. Never uploaded.**

A private brain for the files you'd never give to a cloud AI: Finanzamt letters, contracts, bills, menus, voice memos, meeting notes. You drop a file in and a local model:
1. reads it and answers 20 fixed questions about it (who, what, when, how much, by when, what to do);
2. files it as `brain/<category>/<YYYY-MM>/<date>_<slug>`, with a digest next to it;
3. makes it findable by words, meaning, picture and sound.

Then you ask in the chat. The right half of the screen becomes the answer:
- a grid when there are many hits;
- the letter, PDF or photo itself when there is one;
- a voice memo playing from the right second;
- a generated comparison or timeline.

**Why it wins:** private by design, and demoed with the **Wi-Fi off**. It fits AMD's local-AI story: small quantised open models, OpenAI-compatible, so it moves to Lemonade on Ryzen AI unchanged. And everyone in Germany has the Finanzamt drawer.

One line for intros: *A private, offline brain for your paperwork, notes and voice memos: ask in plain language and the right file opens.*

## 2. What already works (tested 11 Dec)

| Area | Works | Proof |
|---|---|---|
| Start-up | `./scripts/up.sh` loads all 4 models once, warms them, starts API + web; ~8 GB RAM | status table |
| Ingest | Drop a photo, PDF, audio or text file: searchable in ~1 s, read, filed and digested in 15–100 s | 10 demo files + 1 live upload |
| OCR | Tesseract reads photos and scans at upload (~0.2 s), every page of a scanned PDF (10 pages ~4 s); the 4B still reads page 1 | `pytest` 16/16 incl. a 3-page scan |
| Search | "food menu" → 3 menus; tax number → the letter; "Frau Schneider" → memo at 0:19; nonsense → nothing | `curl /search`, browser walk |
| Chat: find | Real tool calls; the user's own words are searched too (no guessed filters); a clear match answers directly | `./scripts/ask.sh` |
| Chat: understand | `read_files` (API `/context`) gives the model facts + best passages + linked files: "what does the Finanzamt want from me?" answers with deadline, extension, late fee and tax number from 2 files; "what's going on with my flat?" connects 4 files | `scripts/demo_check.py` |
| Progress | Card on the canvas while the model works (steps: understanding → searching → reading → writing, live timer) + a working line in the chat | browser |
| Ask this file | Bar above every open file: Explain / What do I have to do? / Connect related files; "this letter" refers to the open file | browser |
| Demo state | `./scripts/restore_demo.sh` puts the checked brain back in seconds (snapshot `data/snapshots/demo-ready`) | run |
| Canvas | Grid/list, image/PDF/audio/text viewers, facts drawer, timeline, compare, back/forward | browser walk 7/9 + fixes |
| Look | Paper-and-ink tokens and Plex fonts built in; ink top bar | build |
| Safety | Unknown file ids refused (the model can't invent files); 127.0.0.1 only; self-check clean | tests |

**Not yet (this is the day's work):**
- Design pieces: binder spines, the EINGEGANGEN stamp, letter highlight, facts drawer, source chips.
- UX bugs: the "uploading" text stays after the file is done; empty search chips stay in the chat; Chrome's PDF toolbar shows.
- Extraction quality: fixed at 12:20 (menus keep "(vegan)", a menu's "valid from" is no deadline, "bis Ende Februar" in a December memo is next year, titles name the sender). The memo was never transcribed in English; that QA note was wrong.
- Missing: favicon, compound splitter, `reindex.sh`.

## 3. On arrival (first 30 minutes, whenever you get there)

| # | Who | Do | Done when |
|---|---|---|---|
| 1 | Saif | Power, table, Mac on charger. `cd ~/Documents/Work/hackathons/papierkram-local-hack && ./scripts/up.sh` | Status table shows 6 rows |
| 2 | Saif | `python3 scripts/demo_check.py` and open http://127.0.0.1:3000 | 5/5 answers as in [PITCH.md](PITCH.md) §1; 3 menus on the right |
| 2b | Saif | Ask the organisers the 3 questions in [PITCH.md](PITCH.md) §6 (format, voice-over, upload) | Answers in PITCH §6 |
| 3 | Saif | Find teammates (pitch: [`../team/TEAM_PITCH.md`](../team/TEAM_PITCH.md)); write names into §5 and `BRAIN.md` | 3 names |
| 4 | Saif | First commit + private GitHub repo + invite ([RUNBOOK §4](RUNBOOK.md#4-team-setup-1115-1200)) | Teammates cloned |
| 5 | All | 10-minute walkthrough on the demo Mac: drop a file, ask 3 questions, show this page | Everyone has seen it work |
| 6 | All | Each reads this page + [RULES.md](RULES.md) + [`../../TEAM.md`](../../TEAM.md); runs `./scripts/setup.sh frontend` or `backend` | Saif on `backend`; the team on `frontend` / `frontend-<name>` |
| 7 | Saif | AMD workshop or booth: ask about **Lemonade** and borrowing a **Ryzen AI laptop**; note what judges care about | 2 notes in `Papierkram/notes/` |

## 4. Architecture in one breath (detail: [ARCHITECTURE.md](ARCHITECTURE.md), [INFRA.md](INFRA.md))

| Port | Process | Model / job | RAM |
|---|---|---|---|
| 8080 | llama-server | Qwen3.5-4B: chat, tools, reading photos | 4.1 GB |
| 8081 | llama-server | Qwen3.5-2B: the 20 questions per file | 2.3 GB |
| 8090 | llama-server | EmbeddingGemma 2: text, image, audio vectors | 0.6 GB |
| 8091 | Python | Moonshine DE + EN speech-to-text (Parakeet optional) | 0.9 GB |
| 8765 | FastAPI | Brain API: ingest, filing, hybrid search, files | 0.1 GB |
| 3000 | Next.js | assistant-ui chat (left) + canvas (right) | 0.1 GB |

- **Ingest:** save → instant index row (+ Tesseract OCR for photos and scans, ~0.2 s) → read (pdftotext / 4B vision / speech; Tesseract for every page of a scan) → 20 verticals → file + digest → embeddings.
- **Search:** BM25 + vectors fused with RRF, DE↔EN synonyms; the result is single, many or none.
- **Chat:** the model calls one of 5 tools, and the canvas follows the tool result, never the model's text.

## 5. Team and roles

| Role | Name | Owns | 12:00–14:00 | 14:00–16:00 |
|---|---|---|---|---|
| **A — Models & ingest** | Saif | `papierkram-api/papierkram/{ingest,extract,media,embed}.py`, `papierkram-models/` | Extraction quality: no "valid from" deadlines on menus; sender names on memos; Behörde letters → `letters`; decide Parakeet (Q4) and switch if yes | Re-ingest the demo set; check all 20 facts per file; ingest speed |
| **B — Search & API** | ______ | `papierkram-api/papierkram/{api,search,store}.py` | Write 15 test queries in `SEARCH.md` and run them; German compound splitter; why-badge wording | Get ≥ 13/15; folder grouping; `reindex.sh` |
| **C — Chat & agent** | ______ | `papierkram-web/app/api/chat/`, `components/chat/` | Hide empty "no files" chips; fix the stuck "uploading" notice; answers always name the file | Voice input (mic → :8091); optional Lemonade backend for the AMD story |
| **D — Canvas & demo** | ______ | `papierkram-web/components/canvas/`, `styles/`, `DEMO.md`, slides | From the board ([DESIGN.md](DESIGN.md) §3): home with binder spines + due-soon, EINGEGANGEN stamp on ingest, letter highlight, facts drawer restyle | Source chips, stat cards, favicon, PDF toolbar; 3 slides; backup video |

If only 2–3 people join: Saif keeps A + C, one person takes B, one takes D.

**Split agreed 11 Dec 13:05:** Saif takes the backend: roles A and B, plus model and API optimisation and the chat agent (`app/api/`). The teammates take the frontend: the role C UI parts (`components/chat/`) and role D. Branches and folders: [`../../TEAM.md`](../../TEAM.md).

**Voice decided 11 Dec:** own build (paperless-ai is inspiration, not a base); add live chat with a live transcript and a voice-only mode. Backend (streaming speech, `/voice/live`, short spoken answers) Saif, UI teammates. Contract: [VOICE.md](VOICE.md).

## 6. Timeline

| Time | What | Done means |
|---|---|---|
| Arrival | §3 | Stack up, team in the repo |
| 12:00 | Hacking: each role starts on its 12:00 column | — |
| 13:00 | **Checkpoint 1** (5 min): each role shows one change running on the demo Mac | 4 small demos |
| 14:00 | **Checkpoint 2**: search test ≥ 13/15; demo set re-ingested with clean facts; Parakeet decided | Numbers in `SEARCH.md`, decision in `BRAIN.md` |
| 15:00 | **Checkpoint 3**: design pieces in; compare + timeline polished. Behind? apply the cut list (§9) | — |
| 15:30 | **Wi-Fi off** full run of the demo | Works offline |
| 16:00 | **Feature freeze.** Merge to `main` (Saif's OK). `./scripts/restore_demo.sh` (or reset + reseed, [RUNBOOK §3](RUNBOOK.md#3-reset-the-brain-for-the-demo-do-it-once-before-1600)); PDF slides exported | Clean brain; `demo_check.py` 5/5 |
| 16:00–16:45 | **Record and edit the 2:00 video** ([PITCH.md](PITCH.md) §4), Wi-Fi off | Video ≤ 2:00 + PDF on 2 laptops + USB |
| 16:45 | Hand in video + PDF; `./scripts/up.sh`, warm-up question in case of a live round | Submitted |
| 17:15 | **Demo** | — |

## 7. The show: the 2-minute submission → [PITCH.md](PITCH.md)

**Rule (told to us on the day):**
- We hand in a PDF or video plus a short presentation.
- Everything is **played**, in **2 minutes**.
- It must explain the project, the technical side, and how all the APIs run locally.

[PITCH.md](PITCH.md) has the timed voice-over, the "how it runs locally" slide, the 6-page PDF and the recording steps.

The older 3-minute live script below stays as the plan for a live round, and as the order of shots for the video.

| Time | Say | Do | Tested |
|---|---|---|---|
| 0:00 | "Everyone has a drawer of letters and voice memos they'd never upload to a cloud AI." | Show the top bar; **turn Wi-Fi off** | — |
| 0:15 | "I got this letter from the Finanzamt this week." | Drag `demo-data/live/2026-11-28_brief_finanzamt_erinnerung.png` onto the chat | ✓ ~15–25 s |
| 0:45 | "It read it, answered 20 questions, and filed it." | Open it: facts drawer with sender, deadline, tax number; show `data/brain/tax/` in Finder for 2 s | ✓ |
| 1:05 | "Bring me my food menus." | Grid of 3 menus | ✓ |
| 1:20 | "Compare my menus: which has vegan dishes under 12 euros?" | Compare view; the answer lists all three menus (Pho Chay €11.40, Pizza Marinara €8.50, Grünes Curry mit Tofu €11.50, …) | ✓ |
| 1:45 | "Was hat Frau Schneider am Telefon gesagt?" | The memo opens and plays from 0:19; German answer (Fristverlängerung bis Ende Februar) | ✓ |
| 2:10 | "What do I have to do this month?" | Timeline of December deadlines | ✓ |
| 2:30 | "All of this ran on this laptop: four small open models, 8 GB, Wi-Fi off. Same endpoints run on Ryzen AI with Lemonade." | `./scripts/up.sh status` in a terminal, or the slide | ✓ |
| 2:50 | "Papierkram. Your paperwork, understood. Never uploaded." | End | — |

Backup: the video from 16:30, plus the brain is pre-ingested, so search and viewers work even if a model stalls.

## 8. Rules (detail: [RULES.md](RULES.md))

- Everything on `127.0.0.1`; no cloud calls; fonts and models local.
- The canvas shows only what tools returned. Every number has a source.
- One owner per folder. Contracts change in ARCHITECTURE.md / DESIGN.md first, then code.
- Run `node security/selfcheck.mjs` before every commit. No force-push, no `--no-verify`. Merges to `main` and anything sent to people need Saif's OK.
- Demo data is invented. No real personal documents in `demo-data/` or `data/`.

## 9. Cut list (drop in this order if behind at 15:00)

1. Voice-only mode → push-to-talk with the one-shot `/transcribe` (voice is a feature now: [VOICE.md](VOICE.md)).
2. Lemonade backend → mention it on the slide only.
3. Free-form `render_canvas` → keep the compare and timeline that work.
4. Folder grouping, `reindex.sh`.
5. Design extras (binder spines, stamp) → keep tokens, layout, facts drawer.

**Never cut:** drop → filed → search → one hit opens the viewer; grid for many; Wi-Fi off.

## 10. Decisions (log: [`../BRAIN.md`](../BRAIN.md))

- Chat stays on **Qwen3.5-4B**. The 9B and Qwen4 stay on disk.
- Every model loads once in its own server; speech-to-text has its own (:8091); embeddings go 64 per request.
- A separate extraction server on the 2B, so chat stays fast while files are read.
- 768-d float32 vectors, numpy cosine, per-kind floors.
- **Tesseract OCR layer** (CPU, no model): photos and scans are findable by their words ~1 s after upload; every page of a scanned PDF is read (10 pages in ~4 s); the 4B still reads the image / page 1, and Tesseract's text is the fallback. `PAPIERKRAM_OCR=0` turns it off.
- `render_canvas` checks every file id and gives the model the stored values (fix from 11 Dec).
- Own paper-and-ink look; TOKENS.md wins over older notes.

## 11. Still open

| # | Question | Owner | By |
|---|---|---|---|
| Q1 | Try Lemonade as the chat backend for the AMD angle? | Saif | 13:00 |
| Q2 | Can we borrow a Ryzen AI laptop at the venue? | Saif | workshop |
| Q4 | Speech-to-text: stay on Moonshine or switch to Parakeet (`STT_ENGINE=parakeet`)? | Saif | 14:00 |

## 12. Bring

Laptop + charger, USB-C hub, HDMI/USB-C display adapter, USB-C SSD (to copy models to a teammate), phone hotspot (git only, never during the demo), headphones (to check audio quietly).
