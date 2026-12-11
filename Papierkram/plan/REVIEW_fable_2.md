# Review 2 (Fable): demo risk, plan, docs vs code, judging

**Written:** 2026-12-11, 11:35–12:00, against the running stack and the files as they stood at 11:35.
**Scope:** read-only. Nothing was stopped, started, ingested, reset, edited or committed. This file is the only thing created in the project.

## Verdict

1. The stack is healthy and fast (six processes up, search 1–59 ms, chat turns 4–8 s), and five of the seven demo beats hold.
2. Two beats fail when run the way the script says: **1:20 vegan compare** (no table drawn, wrong answer) and **1:45 Frau Schneider** (wrong file, or the right file with an empty answer and the audio back at 0:00). The "Tested ✓" marks came from single-turn terminal tests with different wording.
3. Spend 12:00–14:00 on the demo path, alone if needed, then freeze the data and snapshot it. Most of the role tasks in FULL_PLAN §5 are polish for a demo that is not safe yet.

## How I checked

| Kind | What | Count |
|---|---|---|
| Read | All plan pages, BRAIN.md, QA report, all listed code, scripts, design README and TOKENS.md | — |
| API (GET only) | `/stats`, `/search` (14 queries), `/deadlines`, `/items/<id>` (6 files), STT `/health` | ~25 |
| Scripts | `./scripts/up.sh status`, `./scripts/check_models.sh` | 2 |
| Chat model | POST to `127.0.0.1:3000/api/chat`, the endpoint `ask.sh` uses: 4 single turns and one 4-turn conversation with browser-style history (tool parts included) | 8 turns |
| System | `ps`, `lsof`, `stat`, `git status`, log tails, `pmset -g batt` | — |

Each finding is tagged **verified** (I ran something and saw it) or **inferred** (from reading code; not run, usually because running it needs an upload, a restart or the network).

The multi-turn harness is a scratch file outside the project: `/private/tmp/claude-501/s/706162215753/scratchpad/convo.py`. Usage: `python3 convo.py "question 1" "question 2" ...` replays the questions as one conversation and prints tool calls, timings and answers in about 25 s. Copy it into `scripts/` if you want a demo regression test (see P4).

---

## 1. Demo risk: the script in FULL_PLAN §7, step by step

| Time | Step | Result | Finding |
|---|---|---|---|
| 0:00 | Wi-Fi off | Not run (network is off limits). Build output has no Google URLs; 34 font files are self-hosted | D8 |
| 0:15 | Drop the Finanzamt letter | Not run (no uploads). **The path in the script does not exist and the file is already in the brain** | D4 |
| 0:45 | Open it, facts drawer, Finder | Facts are right (deadline 2027-01-15, `27/123/45678`). Opening it relies on an 8-second toast; the folder is `tax/2026-11`, not `tax/` top level | D4 |
| 1:05 | "Bring me my food menus." | **Pass.** 3 menus, 4.3 s. Cosmetic issues | D9 |
| 1:20 | "Which has vegan dishes under 12 euros?" | **Fail.** No compare table, two file viewers open, answer leaves out one menu | D2 |
| 1:45 | "Was hat Frau Schneider am Telefon gesagt?" | **Fail.** Single turn: opens the meeting note and invents an answer. In conversation: right memo, no answer text, audio at 0:00 | D1 |
| 2:10 | "What do I have to do this month?" | **Pass, looks weak.** 7 deadlines, answer starts with "Dec 1: Your restaurant menu becomes valid." | D5 |
| 2:30 | `up.sh status` | **Pass.** Two rows show 0.01 GB | C5 |

### D1. Frau Schneider opens the wrong file or gives no answer — blocker, verified

**Evidence.**
- Single turn (same as RUNBOOK §2 line 46): the model called `search_files {"query":"Frau Schneider Telefon","category":"meetings"}`. Result: `single` = "Meeting with the House Management". It then called `open_file f_fcc23` and answered in German about the heating technician, attributing it to Frau Schneider. Wrong file, invented answer.
- In the §7 conversation: `search_files` with `"category":"other"` → none; again with `"category":"other"` → none; a third search without category → `single`, the memo at 19.14 s; then `open_file f_a32wm`. Four steps used, **answer text empty**.
- Straight to the API, the cause is plain:
  - `/search?q=Was hat Frau Schneider am Telefon gesagt?` → `single`, memo `f_a32wm`, hit 19.14 s, 1.1 ms. Correct.
  - same query `&category=meetings` → `single`, the meeting note. Confidently wrong.
  - `q=Frau Schneider Telefon&category=other` → `none`.
- Code:
  - `route.ts:65` runs the own-words rescue search with the model's guessed `kind, category, from, to`, so a wrong category kills the rescue too.
  - `search.py:249-250` drops kind and date when a filter empties the list, but keeps the category.
  - `route.ts:36-38` gives the model 140 characters of summary per hit and no transcript line, so it calls `open_file` to read.
  - `tool-ui.tsx:49` `OpenFileUI` builds `{type: "viewer", id}` without `start_s`, so the viewer that search opened at 19.14 s is replaced by one at 0:00.
  - `route.ts:180` `stopWhen: isStepCount(4)`: four tool steps leave no step for text.
  - `tool-ui.tsx:41-44` (inferred): each `none` search paints "Nothing found" on the canvas and leaves a "no files" chip, so the audience sees two failures before the memo appears.
- The client's speculative search already opens the right memo at 19.14 s in about 25 ms. The deterministic path is right; the model path then breaks it.

**Fix (30 min, `route.ts` + `tool-ui.tsx`, then rebuild).**
1. `route.ts:65`: run the rescue search with the user's words only: `brain("/search", { q: raw, limit: 20 })`. Checked against the API: the menus question stays `many` unfiltered, so the model's filtered 3-menu result still wins there; the Schneider question becomes `single` = the memo.
2. `route.ts:73`: on `single`, put the matching passage into the model output and tell it to stop: "One clear match, already open on the right. Answer from this passage; do not call open_file." The API already returns it as `hit.snippet` (strip the `«»` marks). For non-audio files add the first ~1,200 characters of the text.
3. `tool-ui.tsx:49`: when the canvas already shows a viewer for the same id, do nothing (keeps `start_s`).
4. `route.ts:180`: `stopWhen: isStepCount(6)` plus `prepareStep` returning `toolChoice: "none"` on the last step. `prepareStep` exists in the installed `ai` 7.1.4 (`node_modules/ai/dist/index-*.d.ts`).
5. `route.ts:166-168`: every example in the prompt passes a category, which teaches the model to always guess one. Add one example without it: `"Was hat Frau Schneider am Telefon gesagt?" -> search_files {"query":"Frau Schneider Telefon"}` and the sentence "Pass category only when the user names a kind of file."
6. `tool-ui.tsx:41`: do not paint a `none` result over a canvas that already shows something. This is also role C's "hide no-files chips" task.

### D2. The vegan compare does not draw, and the answer is wrong — blocker, verified

**Evidence.**
- In the §7 conversation, the model called `render_canvas` with `"fields": "items,prices"` (a string). The server accepted it (`route.ts:116` takes any record; `route.ts:136` only reads `fields` when it is an array), so the model was told "drawn". The browser schema `blocks.ts:30` requires an array, so the block is rejected and the view is empty. The model then called `open_file` twice; the canvas ends on the Pho Saigon menu. The answer listed Thai Iced Tea, Mango Lassi and Cà phê sữa đá as vegan dishes and left out Trattoria Luna. 8.0 s.
- With the RUNBOOK wording ("Compare my food menus: which has vegan dishes under 12 euros?"), single turn: search, then a compare with `"fields": ["items","price"]`. It draws. `price` is not a vertical, so that row is a dash. The answer says Trattoria Luna has "No vegan dishes listed". **That is wrong.**
- The stored facts are the cause. `/items/<id>` for the three menus:
  - Pho Saigon keeps the marker: "Pho Chay (vegan)" 11.4, "Bun Tofu (vegan)" 10.9, "Banh Mi Chay (vegan)" 7.9.
  - Baan Siam lost it and mangled names: "Frühlingsrollen" 6.5, "Grünes Curry" 11.5 (source: "Grünes Curry mit Tofu (vegan)"), "Wok" 13.9 (a section header).
  - Trattoria Luna lost it on Bruschetta 6.50, Spaghetti aglio olio 10.50, Pizza Marinara 8.50, Sorbetto 5.50.
- So all three menus have vegan dishes under 12 euros. The expected answer in §7 ("names Pho Saigon") is an artefact of the extraction bug, and a judge who reads the Italian menu on screen can see it.
- `extract.py:104` asks for "line items such as menu dishes ... with their price"; nothing says to keep the full name. `route.ts:145` cuts each file's values at 700 characters, which can cut a menu's item list.
- The §7 wording was never tested: RUNBOOK tests a different sentence, and the QA browser walk had no compare step.

**Fix (20 min for the path, 25 min for the data).**
1. `route.ts:136`: normalise before returning: a string `fields` is split on commas; names that are not verticals are dropped; empty becomes `["items"]`. Return the normalised blocks so the browser check passes. Raise the 700 cap to ~1,500 for compares of up to 3 files.
2. Use a self-contained question that contains "compare": "Compare my menus: which has vegan dishes under 12 euros?" It does not depend on the turn before, and "compare" also stops the speculative repaint (`chat-bridge.ts:16`). Without it, the speculative search for the §7 sentence returns 6 files led by a voice memo (verified at `/search`) and would paint them over the menu grid (read from `chat-bridge.ts`).
3. `extract.py:104`: "items: every dish or invoice line with its full name exactly as printed, including notes in brackets such as (vegan), and its price as a number." Re-run the three menus with `POST /items/<id>/reingest` (no reset needed) and check `/items/<id>` until Baan Siam and Trattoria carry "(vegan)".
4. If the 2B still drops the marker after two tries, add the first 1,500 characters of each menu's text to the compare output so the answer comes from the source text.
5. Rewrite the expected answer in §7 to what the menus say: all three, with two dishes each.

### D3. "Tested ✓" means single-turn in a terminal; the stage is one conversation in a browser — important, verified

**Evidence.** `ask.sh` sends one user message. The browser sends the whole thread with tool parts. In my 4-turn run the model behaved differently from the single-turn runs on the same questions: it skipped `search_files` at 1:20, guessed other categories at 1:45, and ran out of steps. The menus step also adds a `render_canvas` call that the terminal test does not show as a problem (D9).

**Fix (10 min, optional once D1 and D2 pass in conversation).** In `route.ts`, send the model only the last user message plus the previous question and answer as plain text, with no tool parts. Follow-ups like "open the second one" stop working; the four scripted questions become reproducible. Whatever you choose, the acceptance test is §7 as one browser conversation, three times in a row.

### D4. The live drop is not set up and has loose ends — important, verified (preconditions) and inferred (UI)

**Evidence.**
- `demo-data/live/` does not exist; the PNG is still in `demo-data/`. `/stats` shows 11 files including the QA duplicate. RUNBOOK §3 has not been run.
- Dropping the file now returns the existing item (`ingest.py:112-114`), so nothing visibly happens.
- After a reset the letter is read live: 10.5 s vision + 9.4 s extraction on the stored run. That is about 20 s of dead air at 0:15.
- Opening the letter depends on a toast that disappears after 8 s (`ingest-toasts.tsx:18`), or on finding the card in "Recently added".
- The composer chip keeps saying "uploading to brain" until the next message (`ingest-adapter.ts:25`, `thread.tsx:95`).
- The file lands in `data/brain/tax/2026-11/` (date from the file name, `ingest.py:251-258`). "Show `data/brain/tax/` in Finder for 2 s" needs a Finder window opened in advance and one more click into `2026-11`.

**Fix (20 min).**
- Keep "done" toasts for files dropped in this session until clicked, or open the viewer automatically when the dropped file turns ready.
- Replace the Finder beat with the in-app folder view (`browse_folder`, or a click on the path in the facts drawer). One window, no app switch.
- Fill the 20 s: say the three-step line from FULL_PLAN §1 while the card fills. Do not ask a question during the read unless you have tested it: vision runs on :8080, the same server as chat, and I could not test chat speed during an ingest.
- The stuck "uploading" text is on the screen during the money shot. Fix it or cut the chip.

### D5. The deadline timeline opens with a menu — important, verified

**Evidence.** `/deadlines?from=2026-12-01` returns 11 events. The first is `2026-12-01 "The menu becomes valid from this date."`, shown in red as past. Two are dated today. Four are in January 2027, including the QA duplicate. In the conversation the model did pass `to: 2026-12-31` and got 7, and its answer began "Dec 1: Your restaurant menu becomes valid." The prompt example at `route.ts:167` has no `to`. The memo also stores `2026-02-28` for an extension that means February 2027, and its summary says "until February 2026".

**Fix (15 min).** In `extract.normalize` drop deadlines when the category is `food`. Add `"to"` (month end) to the prompt example. In `/deadlines`, hide dates before today unless asked. Re-run the Trattoria menu and the German memo with `/reingest`. The reset removes the duplicate.

### D6. The 16:00 reset and reseed re-rolls every fact one hour before the demo — important, verified

**Evidence.** FULL_PLAN §6 puts "Reset + reseed the brain" at 16:00, after the freeze. Reseeding runs extraction again on 9 files, so titles, items and deadlines can change after the last full test (the Trattoria menu is currently titled just "Restaurant Menu"). `reset_brain.sh` deletes everything and has no backup or restore. `data/brain/.index/brain.sqlite` is 4,096 bytes; all the data (2.27 MB) sits in `brain.sqlite-wal`, so copying only the `.sqlite` file would save an empty database.

**Fix (15 min).** After D1, D2 and D5: run RUNBOOK §3 once (around 13:30), verify the four questions, stop the API, `cp -R data/brain data/brain.snapshot-9files`, start the API. From then on, restore the snapshot (stop API, replace the folder, start API, **reload the browser tab**) before each rehearsal and before the demo. Never re-ingest after the snapshot except the one live letter.

### D7. The memo does not play by itself — important, inferred from code

**Evidence.** `audio-viewer.tsx:30-36` seeks to `startS`; `play()` is only called from the Play button (line 53) and from a click on a transcript line (line 42). The script says "opens and plays from 0:19".

**Fix (10 min).** After the seek, call `a.play()` when the view came from a search hit; the Enter key in the chat counts as the user gesture in Chrome. Test the room's audio output before 16:00. If the room is loud, the highlighted transcript line carries the beat and the say-line should not promise sound.

### D8. Offline rebuilds and machine hygiene — important, part verified, part inferred

**Evidence.**
- Verified: `.next/BUILD_ID` (11:32:02) is newer than `route.ts` (11:31:29) and `tool-ui.tsx` (11:31:42). Runtime is offline-safe.
- Inferred: `app/layout.tsx:2` uses `next/font/google`, which downloads fonts at build time. `start_all.sh:28` runs `npm run build` whenever :3000 is down. A web restart with the Wi-Fi off can fail at the build.
- Inferred: after an API restart, an open browser tab can stay attached to the old event stream. Reload the tab after every API restart.
- Verified: three other projects' `next-server` processes and an `@opennextjs/cloudflare build` were running on the demo Mac at 11:40. Free plus inactive memory was 7.8 GB (INFRA says about 11). The Mac was **on battery at 64 %** at 11:49.

**Fix (10 min).** Do the last web build while online, then do not rebuild. If the web app has to be restarted with the Wi-Fi off, do not use `start_all.sh` or `up.sh` (both build first when :3000 is down, and FULL_PLAN §6 runs `up.sh` at 16:45); run `cd papierkram-web && npm run start`, which serves the existing build. Stop the other projects' servers before leaving. Charger in the bag, plugged in on arrival (FULL_PLAN §3 step 1 says so; do it first).

### D9. Menus step: works, looks slightly off — nice, verified

**Evidence.** After `search_files` the model adds a `render_canvas` file grid (3 of 3 runs), so the canvas ends as a generated view without the Grid/List toggle or why-badges. Before that, the speculative paint shows 4 cards, one of them a voice memo. One menu is titled "Restaurant Menu". In the conversation the answer invented a price range for Pho Saigon ("€10.90 - €13.50").

**Fix (10 min).** Prompt: "After search_files returns files, do not call render_canvas unless the user asks to compare or summarise." Title rule in `extract.py`: use the business name when there is one. Fold into the D2 re-ingest.

### D10. Small things a judge may notice — nice, verified

- No demo file is classed `sensitive` (all "personal"), so nothing is blurred. DEMO.md line 28 tells you to say "sensitive files blurred". Drop the line.
- The letter's "Linked files" are Blue Card, Electricity Bill and the duplicate letter, all through "Max Mustermann". The voice memo about the same letter is not linked (see J4).
- Memo facts: sender "User", reference id `27 1235` (the tax number split across two transcript lines). Keep the facts drawer closed on the memo.

---

## 2. Plan executability

**Short answer:** not as written. The plan assumes the demo path is finished and spends the day on polish. It also assumes three teammates who do not exist yet and cannot run anything on their own laptops.

### P1. The order is wrong: polish before the demo path — blocker, verified by D1 and D2

**Evidence.** FULL_PLAN §5 gives 12:00–14:00 to binder spines, a compound splitter, why-badge wording and Parakeet. None of these is in the 3-minute script. The two failing beats are in files owned by roles A and C, and Saif holds both if fewer than three people join (§5 line 86).

**Fix.** Saif does D1 and D2 first, before any role task. See the task list below.

### P2. No commit, no remote, and teammates cannot run the app — important, verified

**Evidence.** `git status`: 145 files staged, zero commits, no remote, no hooks. RUNBOOK §4 is headed "11:15–12:00", which has passed. Of its three ways to work:
- Option 1 (push, Saif pulls and runs) makes Saif the build server for three people while he owns the demo fixes.
- Option 2 (copy 6.5 GB of models, five brew installs, a Python venv) costs a teammate an hour of a five-hour day on venue Wi-Fi.
- Option 3 says "against mock data"; there is no mock data in `papierkram-web`.

FULL_PLAN §3 step 6 asks everyone to read this page, RULES and their role's pages; for role B that includes SEARCH.md, which describes a different system (C6).

**Fix.**
- Before leaving, on home Wi-Fi: `node security/selfcheck.mjs`, commit, `gh repo create papierkram --private --source . --push` (10 min).
- Onboarding reading: FULL_PLAN §1, §5, §7 and ARCHITECTURE §7 only. Ten minutes.
- Run the demo Mac in `WEB_MODE=dev` during the day so UI changes show without a rebuild; switch to the production build at the data freeze.
- Give UI teammates real data: either pair at the demo Mac, or let them tunnel to it (`ssh -L 8765:127.0.0.1:8765 -L 8080:127.0.0.1:8080`) so the brain and the chat model appear on their own 127.0.0.1. The tunnel needs Remote Login switched on on the demo Mac and a network that lets laptops see each other; it is your call, it is untested, and it goes off again before the demo.
- Merge on the half hour only, and run the demo conversation after each merge.

### P3. Cut these now, not at 15:00 — important

| Task (owner in §5) | Why cut | Evidence |
|---|---|---|
| Decide Parakeet, Q4 (A) | The reason is gone: the German memo is transcribed in German | verified, C2 |
| Behörde letters → `letters` (A) | Changes where the live letter is filed, which the script shows. No gain on stage | inferred |
| Compound splitter, folder grouping, `reindex.sh` (B) | Not in the script; synonyms already cover the demo queries | verified: "Nebenkostenabrechnung" → single |
| Voice input (C) | Loud room, new failure mode, not in the script | — |
| Binder spines, favicon, PDF toolbar (D) | Not in the script | — |
| Reading "all 20 facts per file" (A, 14:00–16:00) | Check only the facts the demo shows: letter, three menus, German memo | — |

### P4. Missing from the plan — important

- **A demo regression test.** The 15 search queries (role B) test `/search`, which already works. Nothing tests the chat path in conversation. Add the four questions as one scripted conversation (the scratch harness does this) and run it after every change to `route.ts`, `extract.py` or the data.
- **Snapshot and restore** (D6).
- **An earlier offline run.** 15:30 (FULL_PLAN §6) or 16:15 (RUNBOOK §7; the two pages disagree) leaves no time to fix what it finds. Do the first Wi-Fi-off run at 14:30.
- **An earlier backup video.** Record one as soon as the path passes (about 14:45). Re-record at 16:30 if the app looks better by then.
- **Stage mechanics.** Who drives and who talks; display mirroring and zoom on the venue screen; audio out; the say-line for each wait.

### P5. What a noon team can do: 12:00–16:00

First: Saif fixes D1 and D2 (12:00–13:00). Everything else waits for that or runs beside it without touching `route.ts`.

| Time | A + integrator (Saif) | B, Python | C, TypeScript | D, canvas and pitch |
|---|---|---|---|---|
| 12:00–13:00 | D1 and D2 in `route.ts`, `tool-ui.tsx`, `blocks.ts`. Rebuild. §7 as one browser conversation | Set up; write the 4-question conversation test and the search checks as a script | Pair with Saif on D1/D2, or take D1 steps 3 and 6 | Three slides and the say-lines; list what the 0:45 beat must show |
| 13:00–13:45 | D2 data fix and D5 in `extract.py`; `/reingest` three menus and the memo; check `/items` | `search.py:249` drop the category in the fallback; `/deadlines` hides past dates; own name out of "Linked files" (J4) | D7 autoplay; D4 sticky toast or auto-open; stuck "uploading" text | Facts drawer and deadline highlight on the letter (the 0:45 beat) |
| 13:45–14:30 | RUNBOOK §3 once with a real live drop; verify; **snapshot**. Lemonade: 20-minute timebox (J3) | `snapshot_brain.sh` / `restore_brain.sh`; fix RUNBOOK §3 and §7 | Speed and "offline" in the top bar, `took_ms` on the search chip (J2) | EINGEGANGEN stamp on the ingest card: it fills the 20 s wait |
| 14:30 | **Wi-Fi-off run 1.** Fix list | | | |
| 14:30–15:45 | Integrate on the half hour; run the conversation test after each merge | Search checks to ≥ 13/15; help with the fix list | Fix list from the offline run; D9 | Compare and timeline polish; first backup video at 14:45 |
| 15:45 | Freeze. Last online build. Restore the snapshot | | | Slides done |
| 16:15 | Wi-Fi-off run 2, rehearse twice | | | Final backup video |

With one teammate: they take the D column, Saif does A and C, and column B shrinks to the snapshot scripts. With none: do the A column, D7, D4 and the slides, and skip the rest.

---

## 3. Docs vs code

ARCHITECTURE.md is mostly right: ports, both flows, routes, the tool table and the code map match the code. Every `--pk-*` token used in components is defined in `styles/tokens.css` (checked with a script). The problems are in the status claims.

### C1. "Every step passed" is not true for two steps — important, verified

- FULL_PLAN §7 lines 111–112 mark 1:20 and 1:45 "✓". DEMO.md line 23: "Every step there passed on 11 Dec." RUNBOOK §2 line 46 expects "single -> the memo at 19.14 s, German answer"; the same single-turn request opened the meeting note.
- FULL_PLAN and DEMO say "Last verified 11:55", RUNBOOK "11:50". The files were last written at 11:35 and 11:34.

**Fix:** mark both rows "fails in conversation, see REVIEW_fable_2 D1/D2" until they pass three times in the browser.

### C2. "The German memo is transcribed in English" is stale — important, verified

FULL_PLAN §2 line 46, ARCHITECTURE §9 line 156, the QA report and BRAIN Q4 all say it. `/items/f_a32wm` has `stt_lang: de` and four German segments (0.0, 9.57, 19.14, 28.7 s). ARCHITECTURE §8 line 142 already explains why. **Fix:** delete the item, close Q4 as "stay on Moonshine", free role A's 12:00–14:00.

### C3. RUNBOOK §3 was not run — important, verified

Line 4 says every command on the page was run once. `demo-data/live/` does not exist, the PNG is still in `demo-data/`, the brain has 11 files. §3 also needs one more line: reload the browser tab after the API comes back.

### C4. Where the letter is filed — nice, verified

DESIGN.md §3 and the design README say `brain/tax/2026-12`. The real path is `data/brain/tax/2026-11/2026-11-28_tax-office-reminder-for-2025-income-tax-declaration.png`.

### C5. Memory figures — nice, verified

RUNBOOK §1 and FULL_PLAN §4 list 0.89 GB for :8091 and 0.10 GB for :8765. At 11:38 both showed 0.01 GB resident (idle pages compressed). `up.sh:32-40` warms 8080, 8081 and 8090 but not 8091. If you show `up.sh status` on stage, two rows will contradict the slide. **Fix:** show a screenshot taken right after start-up, or say "about 7 GB" (the five backend processes summed to 6.96 GB at 11:38).

### C6. SEARCH.md describes a system that was not built — important for role B, verified by reading

SEARCH.md says 256-d float16 vectors, a cosine floor of 0.35, folder grouping, a model2vec fast path, LLM query expansion and `papierkram-api/tests/test_search.py`. The code has 768-d float32, floors 0.62 / 0.67 / 0.66 / 0.70 plus a 0.08 margin, other BM25 weights, none of the optional paths, and no `test_search.py` (the tests are `test_unit.py` and `test_integration.py`, 13 in all). The page is stamped "Last verified 2026-12-11" and role B is told to read it first. **Fix:** put "pre-build spec; the code is `search.py`, summary in ARCHITECTURE §3" on its first line.

### C7. Smaller mismatches — nice, verified by reading

- VERTICALS.md: extraction runs "on the chat server's second slot". It runs on its own server, :8081.
- RULES.md rule 13: "small commits to `main`". FULL_PLAN and RUNBOOK say one branch per role, merge with Saif's OK. Rule 7 refers to `scripts/reindex.sh`, which does not exist.
- README_overview.md: the one-line start points at `~/Models/hackathon` scripts and speaks of 3 screens.
- ARCHITECTURE §9 says owners are in FULL_PLAN §6; they are in §5.
- DESIGN §6: the `stat` block has `source_ids`; `blocks.ts:32` does not. The `table` block is in the schema but not in the `render_canvas` description (`route.ts:110-112`), so the model never uses it.
- RUNBOOK §6 lists "Compare says unknown ids" as the compare failure. The failure I saw is different and silent: the server says "drawn" and the browser rejects the block (D2).
- FULL_PLAN §8 says "Run `node security/selfcheck.mjs` before every commit". There is no git hook; it is manual. A two-line `pre-commit` hook makes it true.

---

## 4. Judging angle

### J1. Being right is the pitch — important

"Every number has a source" (FULL_PLAN §8) is your strongest line at a local-AI event, and the compare answer currently breaks it in front of a menu the judges can read. D2 is the judging fix as much as the demo fix. Once it holds, say the line while the compare table is on screen.

### J2. Put the numbers on the screen — important, 20 min

AMD judges look for speed and footprint. `/search` already returns `took_ms`. Show it on the search chip ("3 files · 58 ms") and show answer time under each reply. Add an online/offline mark in the top bar from `navigator.onLine`: it flips when you turn the Wi-Fi off at 0:00, and the app keeps working under it. That is the proof on screen for the whole three minutes.

### J3. Lemonade: timebox it, then stop — important

The brief says the judges want to see Lemonade and GAIA. Neither is on this Mac (`which lemonade` finds nothing). FULL_PLAN gives Q1 until 13:00 and makes it optional for role C after 14:00. Give it one 20-minute slot after the snapshot (13:45): install, load the same Qwen GGUF, point `CHAT_BASE_URL` at it, run the 4-question conversation. If it passes, the demo's chat runs on Lemonade and you say so. If not, it is one slide: "same OpenAI-compatible endpoints; swap the URL". Do not port the stack to a borrowed Ryzen laptop today. Skip GAIA unless a fourth person is idle after 14:30.

### J4. One cross-modal moment: the letter knows about the phone call — nice, 20 min

The Finanzamt letter and the voice memo are about the same case, and the app does not connect them: "Linked files" matches on the user's own name, which is in every letter. In `api.py:101`, ignore facet values that appear in more than a third of all files, so links come from "Finanzamt" and reference ids. Then the facts drawer at 0:45 lists the voice memo under the letter, and 1:45 can start with a click instead of a typed question. A photo of a letter linked to a sound file, offline, is the picture judges will remember. Only do this after D1–D6.

### J5. What to say, and what not to say — nice

- Say: four small open models, about 7 GB, answers in 4–5 s, search in under 60 ms, zero bytes sent. All measured today.
- Do not say "sensitive files blurred" (D10) or "plays from the exact second" unless D7 is done and the room has sound.
- Open with the letter, not the top bar: the yellow-envelope story from TEAM_PITCH.md is better than a feature list.

---

## Do these first

| # | Do | Minutes | Fixes |
|---|---|---|---|
| 1 | Before leaving, on home Wi-Fi and power: selfcheck, first commit, push the private repo; stop the other projects' servers; pack the charger | 10 | P2, D8 |
| 2 | Schneider path: rescue search without filters; passage in the `single` result; `open_file` keeps the seek position; 6 steps with a forced text step; a prompt example without category | 30 | D1 |
| 3 | Compare path: normalise `fields` on the server; raise the 700 cap; change the 1:20 line to "Compare my menus: which has vegan dishes under 12 euros?" | 20 | D2 |
| 4 | Menu and deadline facts: keep full dish names with "(vegan)"; no deadlines on food; `/reingest` three menus and the memo; rewrite the expected answer in §7 | 25 | D2, D5 |
| 5 | Run §7 as one browser conversation three times. Then RUNBOOK §3 once with a real live drop, verify, and snapshot `data/brain` with the API stopped. Restore instead of reseeding at 16:00 | 25 | D3, D4, D6 |
| 6 | Stage mechanics: autoplay on an audio hit; sticky toast or auto-open for the dropped file; in-app folder view instead of Finder; test audio out; last build online | 20 | D4, D7, D8 |
| 7 | Re-plan at the table: cut Parakeet, compound splitter, folder grouping, `reindex.sh`, voice input, binder spines; first offline run at 14:30, first backup video at 14:45; Lemonade in one 20-minute slot | 5 | P1, P3, P4, J3 |

Total: about 2 h 15 min. Items 2–5 are one person's work and do not need a team.

## Verified vs inferred

**Verified by running something:** stack status and memory; D1 (two chat runs plus three API calls); D2 (two chat runs plus `/items` for the three menus); D3; D4 preconditions (`ls`, `/stats`) and filing path; D5 (`/deadlines`, chat run); D6 file sizes; D8 build freshness, self-hosted fonts, other processes, battery; D9; D10; P2 git state; C1–C5; J3 "not installed".

**Inferred from reading code, not run:** the canvas effects of `none` results and of `open_file` replacing the viewer (D1); the browser rejecting the string `fields` (D2: the server response is verified, the rejection is read from `blocks.ts:30`); the toast, the "uploading" text and the live-drop timing on stage (D4); no autoplay (D7); the build failing offline and the stale event stream after an API restart (D8); chat speed during an ingest; everything about Lemonade beyond "not installed"; the ssh tunnel (P2).

**Not checked at all:** the Wi-Fi-off run, a real upload, the browser UI itself (I drove the chat route, not the page), the design board beyond its README and file headers.
