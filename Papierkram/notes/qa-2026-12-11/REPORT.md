# Browser QA walk — 11 Dec 2026, ~04:30

Haiku subagent with ego-browser on http://127.0.0.1:3000 (written up by the main session; the walker could not write files).

| # | Step | Result | Notes | Screenshot |
|---|---|---|---|---|
| 1 | Open app | PASS | Top bar, chat, canvas; "Loading the brain…" for a few seconds | 01 |
| 2 | "Bring me my food menus" | PASS | search chip, answer, 3 menu cards | 02 |
| 3 | Grid/list, open a menu | PASS | Menu is a PDF in Chrome's PDF viewer + Facts panel | 03–04 |
| 4 | "Was hat Frau Schneider am Telefon gesagt?" | FAIL → **fixed** | Model searched one word ("Telefonat") and got the wrong memo. Fix: `search_files` also searches the user's own words and keeps a clear single hit (`papierkram-web/app/api/chat/route.ts`). Re-tested with curl: memo opens at 19.14 s, German answer | 05–06 |
| 5 | "What do I have to do this month?" | PASS | 5 December deadlines, timeline on canvas | 07 |
| 6 | "27/123/45678" | PASS, chat wrong | Viewer opened the letter but chat said nothing matched. Prompt now says: on a clear match, answer, don't search again. Note: after step 8 two letters carry this number, so it now shows 2 files | 08 |
| 7 | Canvas back/forward | PASS | | 09 |
| 8 | Attach letter_de.png | PASS | 10 → 11 files, ready in ~15 s; notice still says "uploading" afterwards | 10–11 |
| 9 | Console | PASS | Only `404 /favicon.ico` | — |

## Open problems (for 12:00)
0. Embeddings: send texts in batches of 64 per request (4.6 ms each vs 14.8 ms one by one) during ingest and reindex.
1. Ingest notice keeps saying "uploading" after the file is ready.
2. "no files" / "searching…" chips from failed searches clutter the chat.
3. PDFs open in Chrome's own viewer (its toolbar shows "Save to Google Drive"); a plain PDF.js or image render would look calmer.
4. German voice memo transcribed in English, sender shows "Speaker". Fix offered: Parakeet TDT 0.6B v3 (BRAIN.md Q4); if staying on Moonshine, load it in-process (the CLI costs 0.5–1.5 s per call) and use the German model for German audio.
5. Facts panel is hard to read; restyle it after the design board (`Papierkram/design/`).
6. Missing favicon.
7. The QA run added `letter_de.png` to the brain (11th file, same tax number as the demo letter); remove it or reset the brain before the demo.
