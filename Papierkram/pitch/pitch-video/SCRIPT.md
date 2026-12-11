# Papierkram pitch video: narration and timings

Output: `papierkram_pitch.mp4` (1920x1080, 30 fps, 100.0 s). Built with `node render.mjs` from `index.html`, `demo.css`, `pitch.css` and `demo.js`, in the style of the 40 s demo in `../demo/`.

- Voice: ElevenLabs, same voice as the demo, `eleven_multilingual_v2`, speed 1.06 (`tts.py`, lines in `lines.json`).
- Music bed: `assets/music.mp3` at volume 0.07 under the voice, faded in and out (git-ignored).
- Narration: 228 words. Persona and all data are invented test data.
- All numbers come from `Papierkram/pitch/SUBMISSION.md`, `Papierkram/plan/PITCH_PREP.md` and deck slides 7 and 8. Nothing claims the stack has run on AMD hardware: it is "built to move to" AMD's Lemonade server.

## Lines

`lines.json` spells some names for the voice (llama C P P, Kwen, Fast A P I, Next J S). They are written normally below.

| Line | Starts | Ends | Scene | Narration |
|---|---|---|---|---|
| v0 | 0:00.30 | 0:03.38 | Intro | Papierkram. Your paperwork, handled on your own laptop. |
| v1 | 0:03.90 | 0:09.10 | Problem: Tom | Meet Tom, a software engineer from Bengaluru. In September, he moved to Berlin. |
| v2 | 0:09.45 | 0:15.08 | Problem: 16 letters | In three months, sixteen letters arrived. All in German. Each one wants something by a date. |
| v3 | 0:15.40 | 0:22.22 | Problem: cloud chatbot | So he pastes them into a cloud chatbot. That sends his tax ID, salary and IBAN to someone else's server. |
| v4 | 0:22.55 | 0:25.30 | Problem: doctors and lawyers | Doctors and lawyers can't upload their clients' papers at all. |
| v5 | 0:25.55 | 0:28.18 | Bridge into the app | Papierkram does the work right on the laptop. |
| v6 | 0:28.50 | 0:32.34 | 1. Drop in any letter | Drop in any letter. A photo, a PDF, even a voice memo. |
| v7 | 0:32.65 | 0:35.53 | 2. Read and filed | It's read and filed right here. Nothing is uploaded. |
| v8 | 0:35.80 | 0:38.54 | 3. The payment, prepared | The payment is prepared, checked against the bank statement. |
| v9 | 0:38.80 | 0:41.74 | 4. The appointment, checked | The Blue Card appointment: four of seven documents ready. |
| v10 | 0:42.00 | 0:46.62 | 5. The reply, drafted | A reply to his insurer, drafted in German, explained in English. |
| v11 | 0:46.90 | 0:49.71 | 6. Everything at a glance | Everything at a glance: what's filed, and what's due. |
| v12 | 0:50.00 | 0:54.47 | 7. Just ask, out loud | Or just ask, out loud. It answers from his own files, offline. |
| v13 | 0:55.30 | 1:10.32 | How it works | Every file takes five steps. Read. Understand: about twenty questions per letter. File. Connect: the reminder to the bank statement. Act: a draft to pay, book or reply. |
| v14 | 1:10.60 | 1:14.84 | How it works | Plain code checks every date and amount. Zero bytes uploaded. |
| v15 | 1:15.60 | 1:25.55 | Technologies | Four open models run on llama.cpp, in about four gigabytes. Two Qwen models read and answer. EmbeddingGemma searches. Moonshine listens. |
| v16 | 1:25.85 | 1:34.42 | Technologies | Around them: a FastAPI brain, a Next.js dashboard and the desktop bird. Built to move to AMD's Lemonade server. |
| v17 | 1:35.00 | 1:38.02 | Close | Papierkram. Private. Proactive. Never uploaded. |

## Scenes

| Time | Scene | On screen |
|---|---|---|
| 0:00-0:03.7 | Intro | Paper bird, "Papierkram", "Your paperwork, handled on your own laptop." |
| 0:03.7-0:09.3 | Problem: Tom | Card "Tom Mathew, software engineer, invented persona"; an arc draws from Bengaluru to Berlin, "September 2026". |
| 0:09.3-0:15.2 | Problem: letters | A counter runs to 16, "German letters in 3 months"; six real test letters drop into a stack and fan out with German name and English gloss; a red dot lands on each (each wants something by a date). |
| 0:15.3-0:22.3 | Problem: cloud chatbot | A generic "Cloud chatbot" window gets the tax ID letter; chips Tax ID, Health insurance no., Salary, IBAN fly to "Someone else's server", which turns red. |
| 0:22.4-0:25.4 | Problem: professionals | Cards "Doctors / Patient files", "Lawyers / Client files", stamped "Upload not allowed", "§203 StGB". |
| 0:25.4-0:28.4 | Bridge | Caption "Papierkram does it on the laptop"; the app window rises. |
| 0:28.4-0:54.7 | Product, captions 1 to 7 | The demo's seven steps on real screenshots, with the same camera, spotlights, toasts and cursor, a little faster. |
| 0:55.0-1:15.2 | How it works | "Five steps, all on the laptop": Read, Understand, File, Connect, Act draw in as they are named while a letter travels along; Pay, Book, Reply chips; "Plain code checks every date and amount." and a red "0 bytes uploaded" stamp. |
| 1:15.3-1:34.6 | Technologies | "Four local open models on llama.cpp", "All four ≈ 4 GB memory"; rows light up as named: Qwen3.5-4B (74-109 tokens/s, scan read in 3.6 s), Qwen3.5-2B (~20 fields in 3-7 s), EmbeddingGemma (13-125 ms), Moonshine (0.6 s for a 6 s clip), Around them (FastAPI brain with SQLite full-text + vectors, Next.js dashboard, Electron desktop bird); banner "OpenAI-compatible endpoints on 127.0.0.1. No cloud, no API keys. Built to move to AMD's Lemonade server"; note "Numbers measured on the team's laptop (MacBook, M4 Pro), not on AMD hardware." |
| 1:34.9-1:40.0 | Close | Bird, "Papierkram", "Private. Proactive. Never uploaded.", "github.com/HeyitSaif/papierkram", "Built at LOCAL HACK · Copernicus Berlin x AMD · 11 Dec 2026". |

## Re-making it

1. Edit `lines.json`, then run `tts.py` with `ELEVENLABS_API_KEY` (and `ELEVENLABS_VOICE_ID`) set in the environment. It writes `assets/vo/v*.wav` and `assets/vo/vo.json` with each line's length.
2. If a length changes, move the line's start in the `place` map in `render.mjs` and the matching scene times in `demo.js` (each scene's comment names its line and start).
3. `node render.mjs` writes `build_silent.mp4` (git-ignored) and `papierkram_pitch.mp4`.
