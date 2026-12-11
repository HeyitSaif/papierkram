# Pitch v2: the 2-minute video, proactive + reactive

**Update when:** a voice line, a card, a demo answer or the build changes. Re-record with `node scripts/record_demo/record.mjs --all`.
**Last verified:** 2026-12-11, final take on web build `eWX3235FaUTzrrx8u1RPN` (16:04), test brains only (`data/brains/*`, copied to `/private/tmp/papierkram-record/`).
**Supersedes** the script in [PITCH.md §1](PITCH.md) and folds in Gökhan's [PITCH_VIDEO.md](PITCH_VIDEO.md) and the 15-second opening in [OPENING_15S.md](OPENING_15S.md). The rules are still [PITCH.md §"The rule"](PITCH.md): a PDF or a video plus a short presentation, played, **≤ 2:00**, explaining the project, the technical side, and how we used all the APIs **locally**.

## The one sentence

**Papierkram is a private paperwork agent: it prepares the work before you ask (proactive), answers from your own files when you do (reactive), and never uploads a byte.**

## 1. What wins (research, ~20 min, 11 Dec)

| # | Lesson | Source | What we do with it |
|---|---|---|---|
| 1 | Say what it is and who it is for in the first 30 s; tie it to one person's story. | [Devpost: How to make a winning hackathon demo video](https://info.devpost.com/blog/6-tips-for-making-a-hackathon-demo-video) | 15 s across four real lives, then one persona (Tom, newcomer in Berlin) for the rest. |
| 2 | Hook in the first 10–15 s, or you blend in; state the pain so specifically people feel it. | [Kavisha Mathur, "The hackathon insider playbook, from an 8x winner"](https://medium.com/codetodeploy/the-hackathon-insider-playbook-from-a-8x-winner-de83d138bab5) | The first frame is the real app ("On this Mac. Nothing leaves it."), not a logo; the promise lands at 0:15. |
| 3 | Make the demo the hero; skip niche features; focus on the core value. | [Music Hackspace: The 3-minute pitch](https://musichackspace.org/blog/hackathon-presentation-tips) | One wow: a letter drops in, a finished card appears. Everything else supports it. |
| 4 | Use realistic demo content; the recording is the proof. | Devpost (as 1) | Invented but realistic German letters, IBANs that pass mod-97, a real bank statement. |
| 5 | Sync narration with the screen and guide the eye (highlights, zoom); cut setup and loading; don't speed up the voice. | Devpost (as 1) | Orange spotlight on whatever the voice names; waits fast-forwarded with a label, voice at normal speed. |
| 6 | Judges may only watch the first 2 minutes; text-to-speech is fine; upload early. | [Devpost rules example (2-minute cap)](https://gdg-vt-spring.devpost.com/rules), Devpost (as 1) | Master is under 2:00; macOS voice baked in; a captions-only version for a live voice. |
| 7 | Cover every judging criterion explicitly. | Devpost (as 1); [mobil3: what judges see](https://mobil3.xyz/blog/how-to-win-a-hackathon/) (what it does → how it solves it → how it's built) | Story → wow → "how it runs locally" slide → close, the order the rules ask for. |
| 8 | AMD angle: Lemonade Server exposes local models through the OpenAI API standard, so apps move to Ryzen AI NPU + iGPU without code changes. | [AMD: LLM apps on Ryzen AI through Lemonade Server](https://www.amd.com/en/developer/resources/technical-articles/unlocking-a-wave-of-llm-apps-on-ryzen-ai-through-lemonade-server.html) | Every model sits behind an OpenAI-compatible endpoint on 127.0.0.1. We say **"built to move to Lemonade"**, not "runs on Lemonade" (not tried today). |
| 9 | Lemonade also serves vision and speech, and runs on Apple Silicon; NPU acceleration needs Ryzen AI. | [PromptQuorum: Lemonade review](https://www.promptquorum.com/power-local-llm/lemonade-review) | Same shape as our 4 endpoints (chat+vision, extraction, embeddings, speech). |

(Lessons 1–9 come from the search excerpts of those pages; quotes are paraphrased.)

## 2. The 2:00 master

Positioning: a **15-second opening** across all four brains (one real screen per life, zoomed, then the promise), then **one persona** (Tom): **proactive first** (the wow), **reactive second**, **how it runs**, close.

The table is the real cut: `notes/video-2026-12-11/papierkram_demo.mp4` (voice + captions) and `papierkram_demo_captions_only.mp4` (captions only, for Saif to speak over). The generated shot list with exact times: `notes/video-2026-12-11/papierkram_demo_SHOTLIST.md`.

<!-- TABLE -->
| Time | On screen | Caption (baked in) | Voice line |
|---|---|---|---|
| 0:00 | expat brain, zoomed: the trust strip "On this Mac. Nothing leaves it." (tag: Tom · newcomer) | Papierkram reads your paperwork on your own laptop. | "Papierkram reads your paperwork on your own laptop." |
| 0:03 | expat brain, zoomed: card "Appointment 12.01.2027: 4 of 7 documents ready" | A newcomer's Blue Card checklist. | "A newcomer's Blue Card checklist." |
| 0:05 | household brain, zoomed: NetzPlus card blocked ("the IBAN fails its checksum") next to Stadtwerke ready | A household's bills, checked. | "A household's bills, checked." |
| 0:07 | patient brain, zoomed: due list 02.01.2027 long-term EKG and echo, then card "Letter to Muster BKK" | A patient's next appointments. | "A patient's next appointments." |
| 0:09 | lawyer brain, zoomed: due list 23.12 "Defendant must reply to the lawsuit in writing" | A court deadline, worked out. | "A court deadline, worked out." |
| 0:12 | Slide: red stamp, "Ready before you ask. Never uploaded." | Ready before you ask. Never uploaded. | "Ready before you ask. Never uploaded." |
| 0:15 | Slide: Tom's real pile of test letters (thumbnails from his brain), "16 German letters. 3 months." | Tom, new in Berlin: a German letter every week, with his tax ID, salary and IBAN | "Tom moved to Berlin in September. Every week, another German letter, with his tax ID, his salary and his bank details." |
| 0:23 | Slide: Papierkram, "Proactive" / "Reactive" boxes | Your letters, their server? Papierkram reads them on this laptop. | "He won't paste them into a cloud chatbot. Papierkram reads them right here, on this laptop: it prepares the work before he asks, and answers when he does." |
| 0:33 | Dashboard, "Prepared for you": 2 cards (letter blocked, appointment ready), spotlit | Proactive: two jobs prepared before he asked anything | "Nobody has typed anything yet, and two jobs are already prepared: a reply to his health insurer, and a checklist for his Blue Card appointment." |
| 0:42 | Paperclip → the Rundfunkbeitrag reminder PDF is added; upload toast; real wait fast-forwarded with its label (real wait 10.8 s) | A new letter arrives: read on this laptop, checked by code | "Now a new letter arrives: a payment reminder, in German. He drops it in. A local model reads it, and plain code checks every date and amount." |
| 0:52 | New card "Pay 63,08 € to Beitragsservice" appears live (SSE); spotlight: card → transfer slots → checks line | Card ready: 63,08 € · IBAN checked · 8,00 + 55,08 = 63,08 · no payment in November | "Seconds later, the work is done: pay sixty-three euros eight. The IBAN is checked, the late fee adds up, and his November statement shows no payment." |
| 1:02 | Appointment card 12.01.2027, 4 of 7; spotlight on the missing biometric photo | Appointment 12.01.2027: 4 of 7 documents ready · biometric photo missing | "His Blue Card appointment: four of seven documents ready, and what is missing: a biometric photo." |
| 1:09 | Letter card: English gloss → "Show the German letter" → "missing: a passport photo" | Reply already written in German, summary in English · blocked until the photo exists | "His insurer needs that photo too. The reply is already written in German, with an English summary, and waits until the photo exists." |
| 1:18 | Chat: "Did I pay the Rundfunkbeitrag?" typed; real answer (wait fast-forwarded); files open on the right (real wait 7.9 s) | Reactive: he asks, it answers from his own files, with sources | "And it is reactive. He asks: did I pay the radio fee? It answers from his own files, and names them." |
| 1:25 | Pill "On this Mac. Nothing leaves it." → slide: 4 models with ports, brain, web | 4 open models · OpenAI-compatible endpoints on 127.0.0.1 · no cloud, no API keys | "All of it runs on this laptop: four small open models behind OpenAI-compatible endpoints. Qwen 3.5 reads and chats, EmbeddingGemma searches, Moonshine listens. No cloud, no API keys, and built to move to AMD's Lemonade server." |
| 1:42 | Slide: Papierkram + the three other lives | Papierkram · Your paperwork, understood. Simply yours. | "Papierkram. Your paperwork, understood. Simply yours." |

**Length:** 1:47 (107.6 s).
<!-- /TABLE -->

**Why these beats (and what we took from Gökhan's script):**
- Kept from PITCH_VIDEO.md: the first frame is the hook, not a logo; "your letters, their server" contrast; every spoken line is a caption; never fake an answer, show the real waits (fast-forwarded, with a label giving the real seconds); the slogan "Your paperwork, understood. Simply yours."; the law firm and doctors as the "not allowed to upload at all" users.
- Kept: **Tom** (Tom Mathew, from Bengaluru). The expat test files were regenerated for him, so the name on the letters matches the voice.
- Added: the 15-second opening from OPENING_15S.md (expat trust strip, expat checklist, household cards, patient due list + insurer card, lawyer court deadline, slogan "Ready before you ask. Never uploaded."), each on its own brain, zoomed in the edit, with the story name in the caption bar. The later "same engine, other lives" cuts are dropped; the close slide still names the three other lives.
- Changed: no Wi-Fi-off icon. We didn't record with Wi-Fi off, so we don't show it. The app's own pill "On this Mac. Nothing leaves it." is spotlit instead.
- Changed: no mic question. A headless recording has no microphone; the voice question stays for the live demo.
- Dropped: model sizes ("3.4 GB", "8 GB"). The numbers differ between docs; say one only after checking `/system` on the day.

## 3. Speaking over the video (Saif)

Play `papierkram_demo_captions_only.mp4` and read the voice column. The opening is fast (one short line per shot, hard cuts); after 0:15 it slows down to about 135 words a minute.
- Breathe at each slide change; the picture waits for you (every shot is cut to its line plus half a second).
- When the "fast-forward" label shows, you can add: "that's the real wait, sped up."
- If you lose your place: the caption bar at the bottom always shows the current line in short.
- With the built-in voice instead: play `papierkram_demo.mp4` and stay quiet.

## 4. PDF slides (6 pages, titles + one line each)

1. **Papierkram** · Your paperwork, understood. Simply yours. (team names)
2. **A German letter every week** · Tom's tax ID, salary and IBAN, in files you'd never upload to a cloud AI.
3. **Proactive: the work is ready before you ask** · A reminder arrives → "Pay 63,08 €": IBAN checked, 8,00 + 55,08 = 63,08, no payment in November; checklist 4 of 7; German reply letter waiting for the photo.
4. **Reactive: ask, in English or German** · Answers from your own files with sources; tools: search, read files, due list, linked files, case memory, prepared cards; fills PDF forms.
5. **How it runs locally** · Qwen3.5-4B :8080, Qwen3.5-2B :8081, EmbeddingGemma :8090, Moonshine :8091, FastAPI brain :8765, Next.js :3000; all OpenAI-compatible on 127.0.0.1; code decides dates and amounts; built to move to AMD Lemonade on Ryzen AI.
6. **Same engine, other lives** · Household (wrong IBANs caught, duplicate scan caught), GP practice (insurer reply ready), law firm (court deadline 23.12). Never uploaded.

Stills for the slides: `notes/video-2026-12-11/stills/`.

## 5. Every claim, checked

| Claim in the video | Checked against |
|---|---|
| 16 letters, bills, voice memos; tax ID, salary, IBAN inside | `demo-data-expat/` (16 files), DEMO_EXPAT.md table |
| Two cards prepared before any question | `/drafts` on the expat copy before the drop: letter (blocked), appointment (ready) |
| Drop → "Pay 63,08 € to Beitragsservice" card, IBAN checked, 8,00 + 55,08 = 63,08, no payment in the November statement | the card text recorded in the take (`notes.json`), real wait in the fast-forward label |
| "A local model reads it, plain code checks every date and amount" | V2_PLAN §1 ("A pipeline, not an agent"); proactive.py builds the cards |
| Checklist 4 of 7, biometric photo missing | appointment card on screen |
| Reply in German with English summary, blocked until the photo exists | letter card: gloss, "Show the German letter", "missing: a passport photo" |
| "Did I pay the Rundfunkbeitrag?" → not paid, 63,08 €, by 15.12, sources named | the take's answer (`notes.json`), also notes/demo-flows-2026-12-11/expat.md (PASS) |
| Opening: household bills checked (Stadtwerke ready, NetzPlus blocked: IBAN fails its checksum) | household take (`/drafts` on the copy); household.md; USE_CASES §2 |
| Opening: patient's next appointments (02.01.2027 long-term EKG and echo, 01.01 X-ray) + "Letter to Muster BKK" | patient take (`/due-soon` on the copy); patient.md |
| Opening: court deadline worked out (23.12, reply to the lawsuit; served 09.12 + 2 weeks) | lawyer take (`/due-soon`); lawyer.md (PASS). The 03.02 "Mental hearing" line is outside the 31-day list, so it is never on screen |
| Scenario takes (not in the master): household duplicate scan "already in your brain"; patient reply ready; lawyer "When must we answer the court?" → 23.12, hearing 03.02.2027 | `notes/video-2026-12-11/takes/` |
| 4 open models behind OpenAI-compatible endpoints on 127.0.0.1, no API keys | PITCH.md §2, ARCHITECTURE.md, the dashboard pill |
| Built to move to AMD Lemonade | wording rule in PITCH.md §2 (we have not run it on Lemonade) |

## 6. Likely judge questions (one line each)

- **Does it run on AMD?** Every model is behind an OpenAI-compatible endpoint, the same API Lemonade serves on Ryzen AI; we built and tested on an M4 Pro today and have not run Lemonade yet.
- **What if the model gets a number wrong?** It doesn't decide numbers: code reads dates, amounts and IBANs and checks them; a card with a failed check is blocked and says why.
- **Does it send or pay anything?** No. It prepares; buttons act (Copy, Calendar, Print, Mark paid). Nothing is sent by itself.
- **Why not the cloud?** Tax IDs, health and client data. Doctors and lawyers often may not upload at all (§203 StGB).
- **How fast?** Card 4–15 s after the drop on this laptop; chat answers 2–16 s (the fast-forward labels show the real times).
