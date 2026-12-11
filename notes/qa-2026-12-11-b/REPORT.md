# Papierkram QA walk, 2026-12-11 (run b)

Target: http://127.0.0.1:3000, one chat conversation (TaskSpace 86, page p1). No reloads, no code or server changes. Times are wall-clock from Enter until the answer text stopped changing, so they are approximate.

| Step | What I did | What I saw | Seconds | PASS/FAIL | Why |
|---|---|---|---|---|---|
| 1 | Opened 127.0.0.1:3000 | Chat left, canvas right, 11 files, no error. step01-open.png | n/a | PASS | Layout correct |
| 2 | Sent "Bring me my food menus" | Progress card "Working on it" top-right with "Understanding your question / Found 3 files / Writing the answer" (step02a-during.png). Answer: "I found your three food menus: Pho Saigon Restaurant, Trattoria Luna, and BAAN SIAM Thai Kitchen" | ~2 (card showed "Done 1.6 s") | PASS | Card visible while working, three menus named, 3 menu files on canvas |
| 3 | Sent "Compare my menus: which has vegan dishes under 12 euros?" | Answer lists vegan dishes with prices for all three restaurants (Pho Chay 11.40, Pizza Marinara 8.50, Grunes Curry mit Tofu 11.50). Errors: "Tom Kha Gai" and "Banh Mi" (8.50) listed as vegan but not marked vegan on the menu; Tom Kha Gai is normally not vegan | not measured precisely (my timer stopped early) | PASS (content caveat) | Structure met; two items wrongly included as vegan |
| 4 | Sent "Was hat Frau Schneider am Telefon gesagt?" | German answer: extension to end of February 2027 possible in writing via Elster, original deadline 15 January 2027. Audio opened, "jumped to the match at 0:19". Answer adds "(bzw. der Ostermorgen)", which is garbled from the transcript | ~18-20 | PASS | Content and audio jump correct; the Easter remark is an invented detail |
| 5 | Clicked "What do I have to do?" in the "Ask this file" bar | Question sent: "What do I have to do about 'Voice memo: call with the Finanzamt', and by when?" Answer: written Elster application, deadline 28 Feb 2027, otherwise 15 Jan 2027 | ~17 | PASS | Bar present, answer gives action and dates. Same "Easter Monday" error repeated |
| 6 | Sent "What's going on with my flat?" | Several bullets (heating/WarmTech, 186.40 EUR due 31 Dec, advance rise to 155 EUR, bike shed keys, cleaning receipts). Bullets do not name their file inline; source chips show the files | ~15.5 | PARTIAL | Multi-file content correct, but no per-bullet file naming. Stray word "links" in the first line |
| 7 | Sent "What do I have to do this month?" | "Deadlines · 6" card; six December items listed; right pane shows a deadlines timeline (step07b-after.png) | ~19.6 | PASS | Timeline and list both present |
| 8 | Console messages | ego-browser cannot read console output from before the session started without reloading, so nothing captured | n/a | NOT RUN | Tooling limit |

Slowest step: step 7 (~19.6 s), then step 4 (~18-20 s).

Other observations: the progress card sits over the top-right of the canvas and covered the upper-right corner of the first menu card while working (step02a). Answers sometimes add wrong or garbled details (the Easter Monday line, the vegan labels). Screenshots are in this folder as step01-step07 files.
