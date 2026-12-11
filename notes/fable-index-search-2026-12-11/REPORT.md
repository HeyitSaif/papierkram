# Papierkram: indexing, search and file management

Review and design, Fable, Fri 11 Dec 2026. Tags: **M** = measured today, **R** = read in the code (not run), **I** = inferred.
Saved by Saif's session (the sub-agent could not write files). Prototype scripts: [`prototypes/`](prototypes/).

## 0. The short version

1. **Search is not the weak part; extraction is.** The main source is in the top 3 for 37 of 45 test queries. The 2B gives a wrong or invented deadline in 15 of 50 rows and the main amount in 1 of 15 money documents (M).
2. **A zero-model rules pass fixes most of it.** Prototype on the same 37 files: wrong deadline rows 15 → 1, five corrected to the right date (court 17.12 → 23.12, "by Monday" → 14.12), no correct row lost. Main amount right in 13 of 15 instead of 1 (M, but the rules were written while looking at these texts).
3. **Fusion is the one search bug worth fixing.** RRF with k = 60 on a small brain ranks by "how many lists is the file in", and the image list holds almost every scan. Score-aware fusion lifts top-1 from 32 to 38 of 45 alone, 41 with id detection and synonyms (M, offline replica that reproduces the API ranks).
4. **"What do I have to pay / what is due / is anything overdue" must not go through search.** `/due-soon` already holds every payment due in the next two weeks (M); `/ask` and the chat tool do not use it.
5. **Linking today is close to random.** `related` = any shared facet value: precision 0.22, recall 0.46 against 41 true same-matter pairs (M). Canonical ids + name normalisation + text mentions + hub cut-off: precision 0.66, recall 0.98 (M).
6. **5,000 files is a non-issue for queries and a real issue for ingest.** Search 14 ms, vector rebuild 36 ms, 37.5 MB RAM (M, synthetic brain). Ingest at 10–16 s per file is 14–22 hours of model time (I from M).
7. **Docs and code disagree.** The code keeps 768-d float32; `SEARCH.md` describes 256-d float16 and four features that do not exist (R). Keep the code, fix the document.

## 0.1 How this was measured

| What | How |
|---|---|
| Brain | Own API on `127.0.0.1:8767`, scratch brain `/private/tmp/fable-brain/brain`. |
| Data | `demo-data-expat/` (16 files) and `demo-data-plus/` (21 files + 1 byte-identical copy). 37 items, all `ready` on the first try. |
| Questions | 9 from `DEMO_EXPAT.md` and 12 from `DEMO_PLUS.md` through `GET /search` and `POST /ask`; 24 short lookups I wrote ("payslip", "12 O 345/26", "Miete"). |
| Expected files | From `scripts/make_demo_expat.py`, `scripts/make_demo_plus.py` and the two demo documents. My labelling. |
| What-if runs | A Python replica of `search.search()` with switches, on a copy of the scratch database. |
| Scale | The 37 files cloned to 5,000 (12,223 vectors with noise) in a third scratch database. No model involved. |
| Security check | `node security/selfcheck.mjs --ci --quiet` → CLEAN (repo-only mode, so it did not scan the machine). |

**Limits:** 45 queries and 37 files give a direction, not a benchmark. The synonym list and the lookup set were written after seeing failures, so the "after" numbers are optimistic. Both personas sat in one brain, which no real user has. Timings include contention with the other sessions.

## 1. Indexing as it is

### 1.1 The pipeline, with times (M) and problems

| Stage | Where | Time (M) | Problem |
|---|---|---|---|
| Upload, sha256, fast text, instant vector | `ingest.ingest_bytes` | 0.06–0.1 s text, 0.13–0.36 s audio, 0.55–0.8 s PDF/image, 1.7 s scanned PDF | A duplicate returns the old row and stores nothing about the second sighting (`ingest.py:114`). |
| Vision (4B) | `ingest.process` → `_vision` | 3.1–13.8 s | Only page 1 of a scan goes to the 4B; later pages rely on Tesseract. |
| OCR | `media.ocr_image`, `ocr_pdf` | 0.16–0.34 s per image, 3.36 s for 3 pages | English data only (`/system`: `langs: eng`). "12 O 345/26" becomes "120. 345/26"; "6.900,00" becomes "6. 900, 00" next to a garbled word. |
| Speech | `media.transcribe_auto` → 8091 | 3.7–6.3 s with the audio vector | A German GP dictation came back as English nonsense (`stt_lang: en`). "Hausverwaltung" → "horse were all tongue", "Baufix" → "Bufix". |
| Extraction (2B, card then details) | `extract.verticals` | 4.4–29 s (card 1.5–16.5, details 2.9–23.5) | The slow and the wrong part, see 1.2. Two calls in sequence; the agy report measured 8.9 → 4.2 s in parallel. |
| Filing | `ingest.process` step 6 | < 0.01 s | A wrong date or category files it in the wrong folder (bank statement → `work/2026-11`). The file-name date only wins when the model said exactly today (`ingest.py:281`). |
| Digest + INDEX.md | `render_digest`, `_index_row` | < 0.01 s | INDEX.md is append-only; PATCH and trash never update it (R). |
| FTS, facets, deadlines | `_write_fts`, `process` | < 0.01 s | Facets store the model's strings as they are, so one id has three norms (1.2). |
| Chunks | `process` | — | Only for multi-page PDFs, audio and text over 2,500 chars: 18 chunks for 37 files. 1,500-char windows cut mid-sentence and carry no title (R). |
| Re-embed | `embed.texts` | 0.04–0.2 s | Fine. |

Wall time: 16 expat files in about 253 s (15.8 s per file), 21 plus files in at most 213 s (about 10 s per file), two workers.

### 1.2 Extraction quality on the 37 files (M)

| Field | Result | Examples |
|---|---|---|
| `deadlines` | 50 rows, **15 wrong** | Court answer 17.12 (text: two weeks from service on 09.12 → 23.12). "By Monday" → 01.12 (should be 14.12). "In 3 Monaten" → today. Roth letter → today. Contract start dates as deadlines (3). Document date as deadline (4). |
| `money` | filled in **4 of 37** files; main amount right in **1 of 15** | Missing: 63,08 · 44,99 · 133,40 · 1.240,00 · 1.250,00 · 612,30 · 8.400,00 · net 3.346,48. Baufix scan: 600 instead of 6.900. |
| `doc_date` | wrong in 3 | Bank statement 2026-11-09 (file name says 12-09), lease 2026-02-15, Baufix scan 2026-11-18. |
| `category` | off in 7 | Both Rundfunk letters → tax, bank statement → work, Stadtwerke Mahnung → letters. |
| `reference_ids` | junk and variants | "§ 19 Bundesmeldegesetz", "10245 Berlin", amounts (190, 960, 8400), "Steuernummer 386,75". The case number has three norms: `12o34526`, `schneiderbaufix12o34526`, `12034526` (OCR). Payslip IBAN "…4471", bank statement "…7108" for the same account. |
| `people`, `orgs` | hubs and variants | The owner is in `people` of 14 files. "Dr. Hartmann" / "Dr. J. Hartmann", orgs filed as people, "User" as an org, "geb. 14.03.1993" as a person. |
| Titles | prompt leak | The German dictation is titled "Voice memo: call with the Finanzamt", an example in `extract.system_prompt` (`extract.py:99`). |
| Keywords | often German only | The payslip has no "payslip", "salary" or "Kirchensteuer" keyword. |

`/due-soon?today=2026-12-11` on this brain shows the effect (M):
- 28 rows, of which 7 are wrong or invented.
- The October Rundfunk registration sits in "overdue" for ever.
- The same event appears two or three times because several files mention it.
- 4 of the 5 real payments have no amount.

### 1.3 What a rules pass does to this (M, prototype)

It runs after `extract.normalize`, about 150 lines, no model. For each extracted deadline: **keep** if the date is written in the text and is not the document date, **fix** to a date computed from the text, otherwise **drop**.

| | Before | After |
|---|---|---|
| Deadline rows | 50 | 41 |
| Wrong rows | 15 | 1 (the report's signing date 30.11, which is written in the text) |
| Corrected to the right date | — | 5: 23.12 court, 14.12 "by Monday", 15.09 registration, 28.02.2027 lab check, 02.01.2027 referral |
| Correct rows lost | — | 0 |
| Main amount right (15 money documents) | 1 | 13 (misses: 63,08 is not on a "total" line; the Baufix scan needs German OCR) |

The first version had no spoken dates ("the 18th", "23rd of December") and dropped four correct rows from voice memos. This is row 8a of `BRAIN_HUB.md` and step 1 of `V2_PLAN.md` §3; the patterns are in appendix A.

### 1.4 Documents against code (R)

`Papierkram/plan/SEARCH.md` describes these, and the code has none of them:
- 256-d float16 vectors
- BM25 weights title 5 / keywords 4
- cosine floor 0.35
- LLM query expansion
- folder grouping
- a static model2vec fast path
- `tests/test_search.py`

The code has 768-d float32 (`config.EMBED_DIM`, `store.put_vectors`), weights `8, 10, 5, 4, 3, 3, 2, 1` and floors 0.62–0.70. The `expand` parameter of `GET /search` is accepted and ignored. At 5,000 files float32 costs 37.5 MB (M), so there is no reason to truncate.

## 2. Search quality

### 2.1 Baseline (M, through the API)

| Set | Top-1 is an expected file | Main source in top 3 | Any expected in top 3 | Expected files in top 3 | in top 5 | Search time |
|---|---|---|---|---|---|---|
| Expat, 16-file brain | 6 / 9 | 7 / 9 | 9 / 9 | 10 / 16 | 11 / 16 | 12–38 ms |
| Expat, 37-file brain | 6 / 9 | 7 / 9 | 9 / 9 | 9 / 16 | 10 / 16 | |
| Plus, 37-file brain | 7 / 12 | 9 / 12 | 10 / 12 | 14 / 22 | 17 / 22 | 13–33 ms |
| Lookups, 37-file brain | 19 / 24 | 21 / 24 | 23 / 24 | 33 / 42 | 35 / 42 | |
| **All 45 (37-file brain)** | **32** | **37** | **42** | **56 / 80** | **62 / 80** | |

`POST /ask` (3.0–7.8 s each): of 21 questions 8 correct, 4 mostly correct, 3 partial, 6 wrong.

### 2.2 Why answers fail (M)

| Question | What happened | Root cause |
|---|---|---|
| What do I have to pay in the next two weeks? | "Pay the plumber" and "8,400 to Bufix". NetzPlus rank 8, Stadtwerke 5, Meyer 25. | **Intent**: a date-range question sent to search. Amounts missing (extraction). |
| Is anything overdue? | Answers with the other persona's Rundfunk reminder; Stadtwerke Mahnung rank 6. | **Intent**; no synonym overdue ↔ Mahnung; two personas in one brain. |
| What do I have to do before Christmas? | `mode=single` on the voice memo; no 63,08 €; invents "book the Blue Card appointment". | **Mode decision** (the 1.6× rule) + intent + extraction. |
| Did I get the internet bill twice? | "No." | **File management**: the duplicate upload left no trace. |
| When must we answer the court in 12 O 345/26? | "17.12." Team notes with 23.12 at rank 8. | **Extraction** (relative deadline). The id is not detected: tokens are split and "345/26" is 5 characters. |
| What does the health insurer need, and by when? | Answers Krankenkasse Spree 18.12; the right letter is rank 4. | **Fusion** + two personas in one brain. |
| Why is my net salary lower than my colleague's? | Payslip found; model "cannot find the reason". Registration (rk) and the colleague chat not retrieved. | **Linking** (no fact link rk ↔ Kirchensteuer). "colleague's" becomes the phrase "colleague s" (**parse**). |
| What can I deduct in my tax return? | Tax-ID letter first; moving invoice not returned. | **Category boost** pulls tax letters up; nothing connects "deduct" to an invoice (**linking**). |
| Did I pay the Rundfunkbeitrag? | "No", but from the registration; bank statement rank 6–7. | **Linking**: the statement names "Beitragsservice" only in its text. |
| What did the landlord say on the phone? | Right amounts, garbled names. | **Speech-to-text**. |

Single probes (M):
- "Beitragsnummer 492 718 305" is not recognised as an id; the bare number is.
- "biometric photo" turns `photo` into a hard `kind=image` filter.
- "Miete" puts the bank statement at rank 11: its one full-text hit loses to files that sit in the weak text list and the image list.

### 2.3 The fusion problem

RRF adds `weight / (60 + rank)` per list. With at most 37 candidates, rank 1 and rank 10 differ by 15 %, while being in one more list doubles the score. The image list is not selective for text queries: cosine between page images of *different* documents has median 0.787, p95 0.855, max 0.913 (M), against a floor of 0.66 and a margin of 0.08.

### 2.4 What the cheap changes buy (M, replica on the 37-file brain, 45 queries)

| Variant | Top-1 | Main in top 3 | Found in top 3 | Found in top 5 |
|---|---|---|---|---|
| Code today | 32 | 37 | 56 / 80 | 62 / 80 |
| Only: RRF k = 10 | 34 | 36 | 56 | 62 |
| Only: image list off for text queries | 31 | 37 | 57 | 65 |
| Only: 110 more DE↔EN synonyms | 32 | 38 | 57 | 64 |
| Only: id n-grams + O/0 folding | 33 | 38 | 60 | 66 |
| Only: possessive and 1-letter token fix | 32 | 37 | 56 | 62 |
| RRF k = 10, BM25 × 1.5, image × 0.3, ids, tokens, soft kind | 35 | 38 | 63 | 71 |
| **Only: score-aware fusion** | **38** | 39 | 64 | 68 |
| Score fusion + ids + tokens + soft kind | 38 | 40 | 66 | 71 |
| **… + synonyms** | **41** | **42** | **68** | **72** |

No variant produced a wrong `single` on these sets. I did not time the replica; none of the changes adds a model call.

Score-aware fusion as tested: `score = bm25 / best_bm25 + Σ w · clamp((cos − floor) / 0.15, 0, 1)` over text (1.0), chunk (0.7) and audio (0.5), plus 0.15 for the soft category and a large bonus for an exact id. The image list counts only when the query asks for a picture. The "fused ≥ 1.6 × second" single rule was switched off for this run and needs new thresholds.

What stays wrong after all of it:

| Still failing | Fix |
|---|---|
| "pay in the next two weeks", "before Christmas" | Route to `/due-soon` (2.5). |
| Net salary (registration not found), deductions (moving invoice not found), Rundfunk paid (statement still rank 6) | Links and facts, section 3. Search cannot know that "rk" explains church tax. |
| Health insurer (rank 4) | One brain per person or household (3.4). |

### 2.5 Changes, in the order I would make them

| Change | Where | Note |
|---|---|---|
| Due-intent routing | `manage.ask` (`manage.py:314`); `get_deadlines` in `papierkram-web/app/api/chat/route.ts:281`, which calls `/deadlines` today | On `pay / due / overdue / deadline / fällig / zahlen / Frist / before <date> / next N days`, read `/due-soon` rows instead of the top 3 files. De-duplicate rows by date + case. |
| Score-aware fusion | `search.search` (`search.py:168`), constants at `75–78` | Keep RRF behind an env switch for one release. Re-run the 30-question bench in `notes/search-bench-2026-12-11/`. |
| Id detection | Exact-id block of `search.search`; facets written in `ingest.process` | Windows of 2–5 tokens containing a digit; fold `o→0`, `l/i→1` on both sides; regex for file numbers `\d{1,3} ?[A-Z]{1,2} ?\d{1,5}/\d{2}`. Store the folded key at ingest. |
| Tokens | `search.tokenize` (`:83`), `fts_query` (`:141`) | Strip `'s`, curly apostrophes and 1-letter parts. Put the prefix `*` on the user's last word, not on the last synonym. |
| Synonyms | `search._PAIRS` (`:46`) | List in appendix B. |
| Kind words | `search.parse` (`:87`), `keep` (`:236`) | A filter only when the query is nothing else ("photos from October"); otherwise a small boost. |
| `single` needs evidence | Mode block of `search.search` | Never `single` without a BM25 hit or an exact id. |
| Category boost | `lists["category"]` | Lower or drop it when the query has two or more content words. |

A trigram FTS table (suggested in the search-bench notes) would help German compounds and partial ids. Not tested here.

## 3. Cross-file linking

`V2_PLAN.md` §4 already fixes the tables (`facts`, `links (src, dst, kind, why, weight, passage)`, `cases`, `case_files`, owner in `meta`). This section is the evidence and the matching rules for row 8b; it does not change that design.

### 3.1 Today against a prototype (M)

`understand._related` (`understand.py:52`) and `GET /items/{id}` join on any equal facet `norm` among ref, orgs and people, with no order and `LIMIT 6` / `10`.

| Linker | Pairs proposed | True pairs found (of 41) | Precision | Recall |
|---|---|---|---|---|
| Today: equal facet norm | 87 | 19 | 0.22 | 0.46 |
| Text-vector cosine ≥ 0.80 alone | 19 | 8 | 0.42 | 0.20 |
| Prototype, shared reference id only | 7 | 7 | 1.00 | 0.17 |
| Prototype, score ≥ 4.0 | 23 | 19 | 0.83 | 0.46 |
| Prototype, score ≥ 2.5 | 45 | 31 | 0.69 | 0.76 |
| **Prototype, score ≥ 1.5** | 61 | **40** | **0.66** | **0.98** |

Ground truth is my labelling: 10 stories from the generator scripts (Rundfunk, flat, job, tax id, health insurer, Mustermann, Baufix, firm contracts, Meyer, NetzPlus) = 41 file pairs. Embeddings cannot do this alone: true pairs have a median cosine of 0.749, all other pairs 0.684 with p95 0.774.

### 3.2 The zero-model linker

1. **Canonical reference ids.** Take ids from the text with labelled patterns (`Beitragsnummer`, `Aktenzeichen`, `Rechnung Nr.`, `Versichertennummer`, `Vertragskonto`, `Steuer-ID` …) and the file-number regex, not only from the model. Cut the label and trailing words; drop postcodes, amounts, years and paragraphs. Key = lowercase letters and digits with `o→0`, `l/i→1`. This links the court order, the team notes and the OCR'd report, which never matched before. Key IBANs by the full number and show the last 4.
2. **Organisations.** Strip legal forms and brackets, then match on a distinctive token (≥ 5 letters, not a generic word such as Hausverwaltung, Krankenkasse, Kanzlei, Praxis). For names that come only from audio, allow one edit ("Bufix" = "Baufix").
3. **People.** Strip titles; key = surname + first initial. Drop strings with digits.
4. **Mentions.** Search every other file's text for each known id, organisation token and surname. This links the bank statement to the Beitragsservice and the to-do note to the Meyer invoice. A mention counts half; two files that both only mention something are not linked.
5. **Hubs.** An entity in more than max(5, 25 % of files) is not a link reason. That removes the owner (14 files).
6. **Score.** `3.0 × idf` for an id, `1.5 × idf` for an organisation or person, `idf = ln(1 + N / df)`. Store the reason and the passage with the link, as V2 asks.

The remaining false links are small owners below the cut-off: "Frau Erika Beispiel" (4 bills), "Kanzlei Hartmann" (the firm links its lease to its court case), "User" as an organisation. The next precision step is the owner in `meta`, excluded by name rather than by count.

### 3.3 From links to cases

| Link strength | Rule | Use |
|---|---|---|
| Strong | Same canonical reference id; or same organisation **and** same third person | Same case. A case is a connected component over strong links. |
| Medium | Same rare organisation (in ≤ 4 files) and document dates within 120 days | Same case if the 2B says yes (one JSON yes/no, about 1 s, I); otherwise "related". |
| Weak | One mention, one shared person, or cosine ≥ 0.80 | "Related", shown lower. Never merges cases. |
| Fact | Same normalised fact (`Konfession: rk` = `Religion: rk`; same IBAN; same tax id) | V2 `facts`; this is the church-tax bridge. |

The model is used only for the medium tie-break and the case summary (V2 step 7). Case key = the strongest id, else organisation + year, so a re-ingest gives the same case. Link kinds worth storing: `same_ref`, `mentions`, `same_fact`, `follows` (reminder after invoice), `pays` (bank line with payee and amount within 60 days), `copy_of`, `scan_of`, `version_of`.

### 3.4 People and households

The demo brains hold three owners (Priya Nair, Erika Beispiel, the Hartmann firm). In one brain their files answer each other's questions (M: health insurer, overdue). For the demo, use one brain per story. For the product: an owner list in `meta`, a scope on each file, and search restricted to the active scope unless asked otherwise.

## 4. File management

### 4.1 Duplicates, near-duplicates, versions

| Case | Today | Proposal |
|---|---|---|
| Same bytes | Old row returned with `duplicate: true`, nothing stored (R). "Did I get the internet bill twice?" → "No" (M). | Table `sightings (file_id, name, source_path, seen_at, via)`, one row per upload or watch hit. Put `seen: 2× (names, dates)` into the facts `/context` returns. |
| Same letter as scan and photo | Two unrelated items (R). | `scan_of` link when the 5-word shingle overlap of the texts is ≥ 0.5, or id + amount + date are equal. Different documents never exceed 0.09 here (M). Image vectors cannot decide this: different letters reach 0.913 (M). The demo data has no such pair, so 0.5 is untested (I); add one. |
| Corrected or newer version | Two unrelated items. | `version_of` + `files.supersedes` when id and document type are equal and the text differs; the older one leaves `/due-soon`. |
| Follow-up (reminder after invoice) | Both show as open (M). | `follows` link inside the case; the later document's deadline replaces the earlier one. |

### 4.2 Re-indexing when the prompt, the rules or a model change

Today nothing records which prompt or model produced a row, and a re-run would overwrite what the user corrected (R).

- **New columns on `files`:** `extract_version`, `rules_version`, `prompt_hash`, `model`, `locked_json` (fields the user edited; a re-run never touches them).
- **Three levels, cheapest first:** rules only (no model; run on start when `rules_version` is behind), re-embed (0.04–0.2 s per file), re-extract (4–29 s per file, background queue, newest first, resumable through `requeue_unfinished`).
- **Route and status:** `POST /reindex {level, ids?}` and a line in `/system` ("212 files on extraction v3, 4,788 on v2").

### 4.3 Watched folders and point-at-path (`local.py`, R)

The guard is sound: loopback client, no proxy headers, local Host, allowed roots, the original is never moved. Issues:

| # | Issue | Fix |
|---|---|---|
| 1 | `_seen` lives in memory and `_load()` starts every watch empty. After a restart, a watch made with `existing: false` ingests everything that was already there, and every watch re-reads and re-hashes all its files. | Persist `path → (size, mtime, file_id)` and the `existing` flag. |
| 2 | The source path is thrown away (`ingest_bytes(f.name, …)`), so a moved, renamed or changed file cannot be recognised. | `sightings.source_path`; a changed file at the same path becomes `version_of` the old item. |
| 3 | `_allowed` checks the folder, not each file. A symlink inside an allowed folder is followed to anywhere on disk. | `resolve()` each file and check it against the roots again. **Fixed 11 Dec (Saif's session).** |
| 4 | `/ingest/path` runs fast-text and the instant embedding for every file inside the request: 0.06–1.7 s per file (M on uploads), so 500 files can block for minutes (I). | Insert a stub row and queue it; answer at once. |
| 5 | The ignore list is dot-files and digests. Lock files, archives and slow downloads can be ingested. | Skip `.crdownload`, `.part`, `.tmp`, `~$*`; allow-list of extensions; require two equal scans and a minimum age. |

### 4.4 Trash, edits, filing, INDEX.md (R)

| Area | Today | Proposal |
|---|---|---|
| Trash / restore | DELETE moves the file to `brain/.trash/<id>/` and deletes all rows. Restore re-ingests under a **new id** and runs every model again. | Soft delete: `files.deleted_at`, rows stay, queries filter on it. Restore clears the flag. Hard delete after 30 days. |
| PATCH | Moves the file on a category change; rewrites FTS for title and summary only; no re-embed; digest and INDEX.md stay stale. | Rebuild the FTS row, digest and text vector for the item; record the edited fields in `locked_json`. |
| Filing rules | `brain/<category>/<YYYY-MM>/<date>_<slug>.<ext>` from the model's category and date; 7 categories and 3 dates were off (M). | File-name date and a date found in the text beat the model. Category by sender memory. Cases get a sheet in `brain/_cases/`; do not move files into case folders, since a file can sit in two cases. |
| INDEX.md | Append-only. | Regenerate from SQLite after each ingest burst. |

### 4.5 Scale to 5,000 files

| Measure (M, synthetic: 5,000 files, 12,223 vectors, demo-sized texts) | Result |
|---|---|
| Database size | 97.6 MB |
| Vector cache, full rebuild (runs after every `mark_dirty`) | 36 ms |
| Vector RAM, 768-d float32 | 37.5 MB |
| `search()` without the query embedding | median 14 ms, p95 18 ms |
| FTS top 50 | 1.3 ms |
| `SELECT * FROM files` (`/browse`, `/items`) | 21 ms, 3.3 MB of text |

No vector index, float16 or incremental cache is needed at this size. With long real documents (say 8 chunks per file, 40,000 vectors) the rebuild is roughly 120 ms and RAM 123 MB (I). Do stop selecting `full_text` in list routes.

The limit is ingest. Design for a bulk import:
1. **Tier 0 for everything, at once:** text layer or OCR + instant vector + rules pass. Searchable in under 2 s, with rule-made dates and amounts, no model.
2. **Tier 1 by priority:** 2B extraction for the newest 200 files and anything the user opens or a search returns, then the rest when idle. Vision only for images and scans without a usable text layer.
3. **Progress:** show it per tier in `/system`; the queue already survives a restart through `requeue_unfinished`.

## 5. Retrieval for the agent

Today (R): `/context` returns the card, 13 fact keys, the whole text up to 2,500 chars (else 3 passages of 600 chars, re-embedding every window on each call) and up to 6 unordered related files. `/ask` reads the top 3. `fmtFile` in the chat route prints facts + text + linked files.

| Question type | Give the model | Why |
|---|---|---|
| Due, pay, overdue, "before <date>" | `/due-soon` rows only: date, what, amount, payee, source (rule/model), file id. About 25 tokens per row (I). | 2 of the 6 wrong answers and 1 of the 3 partial ones. The rows exist; the model was handed two voice memos instead. |
| One fact ("what's my tax ID?") | The fact from `facts` with its source file; no text. | V2 owner profile. |
| One document | Rule-checked facts first, then the whole text when short. Demo files are 216–1,117 chars, so passages save nothing here. | For long files: 2–3 passages chosen by BM25 on the question, then cosine on the stored chunk vectors. |
| "Why", "did I", anything across files | The top file + its **linked passages** (≤ 3, each with the reason and ≤ 200 chars) + the case sheet (V2). | The salary, Rundfunk and deduction answers all need a second file that search ranks 6th or lower. |
| Lists ("which invoices are paid") | Cards only, up to 10. | Works today. |

Also:
- Mark facts with their source and tell the model to trust `rule`.
- Drop `image-match` from `why` for text queries.
- Never pass a `reference_ids` entry that failed the id filter; the sticky-note answer repeated "Tax ID 386,75".
- One answer came back in German to an English question (Mustermann timeline, M).

**Reranker or the 2B?** Not now. The fusion change moves top-1 from 32 to 38–41 of 45 without a model call. Qwen3-Reranker-0.6B needs a download, so I could not test it. The 2B as a reranker would add about 1–2 s per query (I) to fix cases that links fix better. Later: try a reranker on the top 10 only when the first two fused scores are within 10 %.

## 6. Ranked actions

### 6.1 Before the demo today (3.8 h in total)

| # | Action | Where | Gain | Hours | Risk |
|---|---|---|---|---|---|
| 1 | Rules pass: verify / fix / drop deadlines, regex amounts with a "total line" picker, file-name date beats the model's date | New `rules.py`, called in `ingest.process` after `extract.verticals` | Wrong deadline rows 15 → 1 of 50, main amount 1 → 13 of 15 (M, prototype) | 1.0 | Medium: tuned on demo texts. Keep the model's row with a `source`; add tests on 6 texts as V2 plans. |
| 2 | Send due / pay / overdue questions to `/due-soon`; de-duplicate by date + reference | `manage.ask`, `route.ts` `get_deadlines` | 2 wrong + 1 partial answer of 21 (I; the rows are there, M) | 0.5 | Low |
| 3 | Score-aware fusion, image list only for picture queries, no `single` without a lexical hit | `search.search` | Top-1 32 → 38 of 45 (M) | 0.5 | Medium: re-tune `single`; keep RRF behind a switch. |
| 4 | Id detection: 2–5 token windows, O/0 folding, file-number regex; store the folded key | `search.search`, facets in `ingest.process` | "12 O 345/26" finds all 3 case files; found-in-top-3 56 → 60 of 80 alone (M) | 0.4 | Low |
| 5 | Record duplicate sightings and show them in the facts | `ingest.ingest_bytes`, `understand.context` | "Did I get it twice?" becomes answerable (I) | 0.4 | Low (one new table) |
| 6 | Synonyms, about 110 pairs | `search._PAIRS` | With 3 and 4: top-1 38 → 41 (M, optimistic) | 0.3 | Low |
| 7 | `related`: skip hubs, order by rarity, limit 5 (drop this if 8b lands) | `understand._related`, `api.py` item route | Precision 0.22 → about 0.6 (I from the prototype) | 0.3 | Low |
| 8 | Kind word as a hint, not a filter | `search.parse`, `keep` | "biometric photo" finds the invitation (M) | 0.2 | Low |
| 9 | Token fix: possessive, apostrophes, 1-letter parts | `search.tokenize`, `fts_query` | Removes a wrong-`single` case (M on a probe) | 0.1 | Low |
| 10 | Remove the "call with the Finanzamt" example from the prompt; one brain per demo story | `extract.system_prompt`; demo script | No leaked titles; no cross-persona answers | 0.1 | Low; a prompt change needs one re-ingest (about 8 min for 37 files). |

If there is one hour: 1, 2, 4, 9.

### 6.2 After the hackathon

| # | Action | Where | Gain | Hours |
|---|---|---|---|---|
| 11 | German OCR data (1.5 MB download, V2 decision 4) | Machine setup; `media.ocr_langs` picks it up | "12 O", "6.900,00" read correctly (I) | 0.2 |
| 12 | Linker + cases as in section 3, owner in `meta` | New `memory.py` (V2 8b), `understand.context` | Recall 0.46 → 0.98 at precision 0.66 (M, prototype) | 6 |
| 13 | Soft delete and restore with the same id | `manage.trash_item`, `restore`, queries | Restore without re-running models; links survive | 2 |
| 14 | Versions and re-index levels | `files` columns, `POST /reindex`, queue priority | Prompt or rule changes roll out without losing edits | 3 |
| 15 | Watch folder hardening (4.3) | `local.py` | No re-ingest surprises, no symlink escape | 2 |
| 16 | Tiered bulk import | `ingest.ingest_bytes`, `worker`, `/system` | 5,000 files searchable in minutes, not after 14–22 h | 3 |
| 17 | Near-duplicate and version links | Linker | Scan + photo of one letter shown as one | 2 |
| 18 | Speech language choice | `media.transcribe_auto`; `_is_german` in `papierkram-models/stt_server.py` | German dictation no longer "translated" | 1–2 |
| 19 | PATCH rebuilds FTS, digest, vector; INDEX.md from SQLite | `manage.patch_item`, `ingest._index_row` | Edits are searchable; the index is true | 1.5 |
| 20 | Card and details in parallel (agy report) | `extract.verticals` | 8.9 → 4.2 s per file (their M) | 0.5 |
| 21 | Chunks by paragraph or page with a title prefix; trigram FTS table | `ingest.process`, `store` | Long documents and German compounds (I) | 3 |
| 22 | Reranker trial on near-ties | `search.search` | Unknown; test on the 45 + 30 queries | 2 |
| 23 | Regression set (45 queries, 50 deadline rows) as tests; rewrite `SEARCH.md` to match the code | `tests/`, `Papierkram/plan/SEARCH.md` | Every change above can be checked in a minute | 1.5 |

## Appendix

### A. Rules pass, as prototyped (`prototypes/rules2.py`)

- **Reference date:** the date in the file name if there is one, else the model's `doc_date`.
- **Explicit dates:** `dd.mm.[yy]yy` and `dd.mm.` (no word boundary after the last dot, for "23.12. !!"), ISO, "12. Januar 2027", "December 10th", "23rd of December", "the 18th" / "am 16." (same month as the reference date, next month if already past), "Ende Dezember" → last day. No year → the next such date, at most 60 days back.
- **Computed dates:** `(binnen|innerhalb|within|in) [einer Frist] [von] <N|zwei|drei|vier…> (Tag|Woche|Monat)` from the anchor (`Zugestellt am`, `Einzugsdatum`, `ausgestellt am`; else the reference date). `(by|bis|am|on|next) <weekday>` → the next such day after the reference date.
- **Per extracted deadline:** label says start / begin / Beginn and the date is not in the future → drop. Date is computed, or explicit and not the reference date → keep. Else an unused computed date exists → replace with the nearest. Else drop.
- **Amounts:** `1.234,56 €|EUR`, `1,234.56`, `EUR 12,00`. Main amount = the largest on a line with `Gesamtbetrag|Rechnungsbetrag|zu zahlen|Zahlbetrag|offener Betrag|Gesamtforderung|Summe|Total|Amount due|Auszahlung|Jahresbeitrag`, else the largest. Known miss: "63,08" stands on a line without such a word; add `insgesamt|noch offen|bitte überweisen`.
- **Still open (V2 8a):** paid markers ("dankend erhalten", "bezahlt"), IBAN + payee, appointments with a time.

### B. Synonym pairs added in the test (each pair both ways)

```
payslip gehaltsabrechnung|payslip entgeltabrechnung|salary gehalt|wage lohn|net netto|gross brutto|church tax kirchensteuer|
broadcasting fee rundfunkbeitrag|radio fee rundfunkbeitrag|tv licence rundfunkbeitrag|rundfunkbeitrag beitragsservice|
moving umzug|relocation umzug|deduct absetzen|deductible absetzbar|tax id identifikationsnummer|tax id steuer-id|
health insurance krankenkasse|health insurer krankenkasse|insurer versicherung|court gericht|court landgericht|lawsuit klage|
witness zeugin|witness zeuge|hearing verhandlung|case number aktenzeichen|probation probezeit|notice period kündigungsfrist|
cancel kündigung|cancel kündigen|termination kündigung|employment contract arbeitsvertrag|paid bezahlt|overdue mahnung|
overdue überfällig|dunning mahnung|late fee säumniszuschlag|late fee mahngebühr|medication medikation|medication medikament|
referral überweisung|discharge letter entlassbrief|lab labor|sticky note notizzettel|handwritten handschrift|
plumber handwerker|plumber klempner|repair reparatur|key schlüssel|registration anmeldung|residence permit aufenthaltstitel|
blue card blaue karte|immigration office ausländerbehörde|passport reisepass|bank statement kontoauszug|transfer überweisung|
direct debit lastschrift|water damage wasserschaden|roof dach|expert report gutachten|car insurance kfz-versicherung|
train bahn|lease mietvertrag|deposit kaution|confirmation bestätigung|certificate bescheinigung|membership mitgliedschaft|
income einkommen|proof nachweis|fee gebühr
```

### C. Prototype scripts (copied into [`prototypes/`](prototypes/))

They expect the scratch brain at `/private/tmp/fable-brain/` (outside the repo, may be cleared on reboot).
- `exp_search.py`, `exp2.py`: search replica and variants.
- `rules2.py`, `rules_check.py`: deadline rules with the 50 labelled rows.
- `money_dup.py`: amount picker and near-duplicate signals.
- `link_proto.py`: linker with the 41 true pairs.
- `scale.py`: 5,000-file test (rebuilds its own database).
- `evalq.py`: the question sets against a running API.

## Top 8 actions

1. Add a zero-model rules pass after extraction (verify, fix or drop each deadline; regex amounts; file-name date wins): wrong deadlines 15 → 1 of 50, main amount 1 → 13 of 15 in the prototype. 1.0 h.
2. Route "pay / due / overdue / before <date>" questions to `/due-soon` in `manage.ask` and the chat `get_deadlines` tool, de-duplicated by date + reference. 0.5 h.
3. Replace RRF with score-aware fusion in `search.search`, count the image list only for picture queries, and never return `single` without a lexical hit: top-1 32 → 38 of 45. 0.5 h.
4. Detect reference ids across 2–5 tokens with O/0 folding and a file-number regex, and store the folded key at ingest: "12 O 345/26" then finds all three case files. 0.4 h.
5. Record duplicate sightings in `ingest.ingest_bytes` and show them in the `/context` facts, so "did I get it twice?" has an answer. 0.4 h.
6. Add about 110 German↔English synonym pairs to `search._PAIRS`: with 3 and 4, top-1 reaches 41 of 45. 0.3 h.
7. Make `related` skip hub entities and order by rarity until the V2 linker lands; the full linker prototype reaches recall 0.98 at precision 0.66 against 0.46 / 0.22 today. 0.3 h now, 6 h for the linker.
8. Fix the tokeniser (possessive `'s`, 1-letter parts), treat kind words as hints, remove the leaked "Finanzamt" example from the extraction prompt, and use one brain per demo story. 0.4 h.
