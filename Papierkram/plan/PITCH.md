# Pitch: the 2-minute submission

> **Current video script (Tom, expat story): [PITCH_VIDEO.md](PITCH_VIDEO.md).** The script in §1 below is the older household version; the recording steps in §4 still apply.

**Update when:** the rules, a demo answer, a model, or a number on the slides changes.
**Last verified:** 2026-12-11 12:30. Every demo answer below was run as one conversation with `python3 scripts/demo_check.py`.

## The rule (as told to us on the day)

We submit **a PDF or a video, plus a short presentation**. All submissions are **played**. It must fit in **2 minutes** and explain:
1. the project;
2. the technical side;
3. how we used all the APIs **locally**.

**Our answer: one 2:00 video.**
- It is a screen recording of the real app with a voice-over.
- Three slides are cut in: the opening, "how it runs locally", and the close.
- The same slides go out as a **6-page PDF**, which also serves as the short presentation and as the backup if the video can't be played.

Ask the organisers at check-in:
- file format and size limit;
- whether a voice-over is OK or someone presents live over the video;
- where and by when to upload.

Write the answers into §6.

## 1. The 2:00 script (≈ 245 spoken words; times are cut points in the video)

| Time | Picture | Voice-over |
|---|---|---|
| 0:00 | **Slide 1**: a drawer of German letters, the word *Papierkram* | "Everyone in Germany has this drawer: Finanzamt letters, bills, contracts, voice memos. Exactly the files you would never upload to a cloud AI." |
| 0:10 | **Slide 2**: "A private brain for your paperwork. Runs on this laptop. Wi-Fi off." with the Wi-Fi-off icon | "Papierkram is a private brain for them. It runs entirely on this laptop. The Wi-Fi is off." |
| 0:17 | App: drop the Finanzamt letter on the chat; the progress card shows the steps; the file lands in `tax/` with its facts | "I drop in a letter from the Finanzamt. A local model reads it, answers twenty questions about it (who sent it, what it wants, by when) and files it under tax." |
| 0:35 | App: "Bring me my food menus" → grid of 3. "Which has vegan dishes under 12 euros?" → compare table | "Bring me my food menus. Which has vegan dishes under twelve euros? It compares all three menus and answers with the real prices." |
| 0:52 | App: "Was hat Frau Schneider am Telefon gesagt?" → the memo plays from 0:19, German answer | "Was hat Frau Schneider am Telefon gesagt? It finds my voice memo, jumps to the second she is mentioned, and answers in German." |
| 1:07 | App: click **What do I have to do?** in the *Ask this file* bar → answer with dates and the late fee, naming both files | "It doesn't just find files, it understands them. Deadline the 15th of January, extension to the end of February, 25 euros a month if I'm late, connected from the letter and the memo." |
| 1:25 | **Slide 3**: architecture (§2) | "How it runs: four small open models, each loaded once behind a local, OpenAI-compatible API. Qwen 3.5 4B for chat, tool calls and vision. Qwen 3.5 2B extracts the twenty fields as strict JSON. EmbeddingGemma puts text, images and audio into one search space. Moonshine transcribes speech. A FastAPI brain does hybrid search over SQLite, and the chat answers only from what the tools return. Eight gigabytes, no API keys, nothing leaves the machine." |
| 1:52 | **Slide 6**: close | "Papierkram. Your paperwork, understood. Never uploaded." |

**Editing rules:**
- Answers take 3–11 s. Show the **progress card for about 1 s** (it proves the work happens on the laptop), then cut or speed up the rest of the wait.
- Keep the progress card's timer visible in at least one shot.
- Never fake an answer. Every shot is the real app; only the waiting is cut.

## 2. "How it runs locally" (slide 3 and slide 4)

```
Browser :3000  Next.js 16 + assistant-ui chat + canvas
   │  /api/chat: AI SDK streamText, 6 tools (search_files, read_files, open_file,
   │             browse_folder, get_deadlines, render_canvas)
   ▼
:8080  llama-server  Qwen3.5-4B Q4_K_M + vision   chat, tool calls, reading scans   4.1 GB  ~51-65 tok/s
:8765  FastAPI brain  SQLite FTS5 + vectors, hybrid search (BM25 + dense, RRF)       13-125 ms per search
   ├─► :8081 llama-server  Qwen3.5-2B   20 "verticals" per file as JSON schema   2.3 GB  9-21 s per file
   ├─► :8090 llama-server  EmbeddingGemma  text + image + audio, one 768-d space  0.6 GB
   └─► :8091 speech-to-text  Moonshine (German + English, in memory)             0.9 GB
All on 127.0.0.1 · every model loaded once at start (./scripts/up.sh) · ≈ 8 GB RAM · M4 Pro 48 GB, Metal
```

**Points worth one line each on slide 4 ("under the hood"):**
- **Local APIs:** every model sits behind an OpenAI-compatible HTTP endpoint on `127.0.0.1`. The app code would run unchanged against a cloud API, but it never calls one. No API keys in the repo.
- **20 verticals:**
  - each file gets the same 20 fields: sender, deadlines, money, reference ids, actions, items, people and so on;
  - they come from a 2B model under a JSON schema;
  - code then checks them (dates, a menu's "valid from" is not a deadline, the year rolls over for "bis Ende Februar").
- **Hybrid search:**
  - keyword (BM25) and meaning (embeddings) are fused with RRF;
  - it answers with one clear match, many matches, or nothing;
  - audio is searched by passage, so the player jumps to the second.
- **Grounded chat:**
  - the model can only show files that exist (invented ids are refused);
  - it answers from the stored facts and the text the tools return, and names the file for each fact.
- **Understand, not just find:** `read_files` hands the model a file's facts, its most relevant passages and its linked files (same office, person or reference number). That is how it connects the letter and the memo.
- **AMD angle:** small quantised open models (GGUF) behind OpenAI-compatible endpoints.
  - This is the same shape AMD's Lemonade server offers on Ryzen AI.
  - Say "runs on Lemonade" only if we tried it today; otherwise say "built to move to".

## 3. The PDF (6 pages, 16:9, paper-and-ink look from [DESIGN.md](DESIGN.md))

1. **Papierkram**: "Your paperwork, understood. Never uploaded." Team names.
2. **The problem**: the drawer; "files you'd never upload to a cloud AI".
3. **What it does**:
   - **Find**: words, meaning, pictures, sound.
   - **Understand**: what it says, what to do by when.
   - **Connect**: letter + memo + bill.
   - Add 3 screenshots.
4. **How it runs locally**: the diagram in §2.
5. **Under the hood**: the five points in §2, plus the numbers (≈ 8 GB, 4 models, 20 fields, search 13–125 ms).
6. **Close**: the line, the repo link (if public), "Wi-Fi off the whole time".

Screenshots come from the recording session (§4). Build the PDF from HTML (same fonts and tokens as the app) with headless Chrome, and export it at the 16:00 freeze.

## 4. Recording (16:00–16:30, on the demo Mac, on the charger)

1. `./scripts/restore_demo.sh`: the brain goes back to the checked demo state.
   - Remove the Finanzamt letter first if we drop it live; see [RUNBOOK §3](RUNBOOK.md).
   - Then run `./scripts/restore_demo.sh save` so the state can be restored again.
2. `./scripts/up.sh status`: all 6 rows up.
3. Run `python3 scripts/demo_check.py`: all 5 answers as in §1.
4. **Turn the Wi-Fi off.**
5. Browser at `http://127.0.0.1:3000`, window 1440×900, zoom 100%, nothing else on screen, Do Not Disturb on.
6. Record with **Cmd+Shift+5 → Record Selected Portion**, sound off. Do the §1 actions in order, in one conversation. Take 3–4 tries and keep the best.
7. Edit in iMovie:
   - cut the waits;
   - add slides 1, 2, 3 and 6 as images (PNG exports of the PDF pages);
   - record the voice-over in iMovie against the cut; read §1 slowly;
   - export 1080p, check it is **≤ 2:00**.
8. Copy the video and the PDF to two laptops and a USB stick.

## 5. Who does what

| Piece | Owner | Done by |
|---|---|---|
| Voice-over text (§1), final numbers | Saif | 15:00 |
| PDF slides 1–6 | Role D (canvas/design) | 16:00 |
| Recording + edit | Saif + one teammate | 16:45 |
| Upload / hand-in | Saif | before 17:15 |

## 6. Organiser answers (fill in on the day)

| Question | Answer |
|---|---|
| Format and size limit | |
| Voice-over OK, or a live presenter? | |
| Upload where, by when | |
