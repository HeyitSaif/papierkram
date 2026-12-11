# Papierkram v2, the proactive brain: brainstorm answer (Fable)

Written 11 Dec 2026, 14:30, against `main` at `5d50a1b`. One of two independent answers to `BRIEF.md`.

**What I read and checked**
- Repo: `BRIEF.md`, the whole `Papierkram/plan/` folder including `BRAIN_HUB.md` and `DEMO_EXPAT.md`, every module in `papierkram-api/papierkram/`, `papierkram-web/app/api/chat/route.ts`, `scripts/make_demo_plus.py`, `scripts/make_demo_expat.py`, the bench notes and the agy optimisation report.
- Running stack, GET only: `/system` (all four models up), `/stats` (11 household demo files, the expat set is not loaded on `:8765`), `/deadlines`, `/items/{id}`, `/context`.
- Web, today: licences and latest releases of the projects in section 1. Rows marked "checked" were looked up on 11 Dec 2026; rows marked "memory" were not.

**What I did not do:** change any file but this one, start or stop a server, download a model, commit. I did not run `security/selfcheck.mjs`, because it writes and deletes files.

---

## The answer in ten lines

1. **v2 is a pipeline, not an agent.** Code decides dates, amounts, recipients and which files belong together. The models only read and write sentences.
2. **Fix the facts first.** A 100-line rules pass (relative deadlines, weekdays, amounts, IBAN, "already paid", grounding) runs before anything is shown. A proactive card with a wrong date is worse than no card.
3. **Memory is four SQLite tables and one search call per file:** `facts`, `links`, `cases`, `drafts`. No graph database, no memory framework, no model call per memory write.
4. **Links carry a reason and a passage.** That closes the church-tax gap: payslip to registration through `Konfession: rk` = `Religion: … (rk)`, payslip to the colleague's chat through the rare word "Kirchensteuer".
5. **Skills are folders in the Agent Skills format** (`SKILL.md` + template), loaded at start. Checks and slot fillers are named functions in our code, so a skill is data, never executed code.
6. **The router is rules, then embeddings, then the 2B with a JSON enum** (about 1 s, rare). Skills are never tools. The chat model keeps the 8 tools of `BRAIN_HUB.md`, the same list for every client.
7. **Most drafts need no model:** payment card, calendar entry, checklist. Only letters use the 4B, and only for 80 words inside a template.
8. **Budget:** text file to card in 11 s today and 6 s with the agy flags; phone photo in 21 s and 16 s; a letter adds 4 to 6 s. Upload stays under 1 s.
9. **Demo:** Priya's December from `demo-data-expat/`. The wow moment is one phone photo that becomes a finished German reply, with her insurance number filled in, the payslip attached, and a warning that the same missing photo also blocks her Blue Card appointment.
10. **Today there are 2.5 hours.** Ship rules, links and three cards in the web app. The floating assistant, the two new chat tools and the skill loader are optional for the demo. The full v2 is about three working days.

---

## 0. The shape of v2

```
file arrives ─► ingest.process() as today (words, vision, 2B extraction, filing, vectors)        [v1]
                    │
                    ▼  new, all in the same worker, nothing blocks the upload
   1 rules.apply()        fix and ground dates, amounts, IBAN, paid state, appointments           code, 10 ms
   2 memory.link()        facts ─► profile, reference ids ─► case, one search ─► links            code, 50-150 ms
   3 skills.route()       which skills fit this file (0 to 3)                                     code; 2B only on a tie
   4 draft.build()        fill slots by code; 4B writes prose only where the skill needs it       0 s or 4-6 s
   5 checks               every number in the draft is in a source; IBAN, sums, weekday           code, 10 ms
   6 drafts.revisit()     re-check open cards that this file touches (tick, paid, clash)          code, < 0.5 s
                    │
                    ▼
   SSE "draft" event ─► card in the web app's Today panel and in the floating assistant's panel
                         Approve / Edit / Dismiss are buttons that call REST. Nothing is sent by the model.
```

The same `drafts` table feeds the dashboard, the bubble's badge and the chat tools. So the chat can't tell Priya something different from what her cards say.

---

## 1. Landscape: what to take

**Recommendation: add no runtime dependency for v2. Take four ideas and one file format, and do one integration (Lemonade) for the AMD story.**

"Checked" means looked up on 11 Dec 2026 (GitHub release snapshot of 9 Dec 2026, shields.io, project pages).

### Agent memory

| Project | Checked | What we take | Cost if we adopted the code |
|---|---|---|---|
| mem0 | Apache-2.0, 70k stars, last tag `ts-v3.3.1` (25 Sep 2026). Its v3 dropped the graph store for entity linking and an add-only fact log. | **Idea:** an append-only fact log with entity links instead of a graph. An independent test found that with a local 3B model one write took a median 16.5 s on CPU and recall was about the same as storing the raw text. So good embeddings matter more than model-extracted memories. | One model call per write, plus a vector store. Too slow and not needed. |
| Letta | Apache-2.0, 26k stars, 0.16.8 (14 May 2026). Memory is now Markdown files in a git-backed folder. | **Idea:** memory the user can open and edit. We already write `.digest.md` and `INDEX.md`; add one `case.md` per case. | A whole agent server. The agent edits memory through tool calls, which is too many steps for a 4B. |
| Graphiti (Zep) | Apache-2.0, 33k stars, `mcp-v1.1.5` (24 Nov 2026) | **Idea:** every fact has a date and can be replaced by a later one (new address, new tariff, a deadline moved by a second letter). One column: `superseded_by`. | Neo4j or FalkorDB, and several model calls per document. |
| cognee | Apache-2.0, 34k stars, v1.6.12 (4 Dec 2026). A Berlin company. | Nothing in code. Worth a conversation after the event. | Builds a graph per document with a model. |
| MemOS | Apache-2.0, v2.0.36 | Nothing. | Self-hosting reportedly needs Neo4j and Qdrant. |

### Agent runtimes and tool calling

| Project | Checked | What we take | Cost |
|---|---|---|---|
| smolagents | Apache-2.0, 31k stars, v1.26.0 (29 May 2026) | Nothing. Agents that write code are the wrong tool for a 4B over private files. | New loop, sandboxing. |
| PydanticAI | MIT, v2.80.0 | Nothing. `extract.chat()` with a JSON schema already gives typed output. | A second agent loop beside the AI SDK one. |
| LangGraph | MIT, 46k stars | **Idea only:** each step saves its state so a crash resumes. We have that in `ingest.requeue_unfinished()`. | Large dependency tree. |
| MCP (python-sdk v2.3.0; FastMCP Apache-2.0, 29k stars, v3.4.13 of 4 Dec 2026) | versions checked, SDK licence from memory | **Later:** a read-only MCP server over the brain (search, read, due-soon), about 40 lines, so GAIA or a desktop assistant can use Papierkram. Not in the product's own path (section 4). | A process boundary and JSON-RPC for calls that are plain Python functions today. |
| Agent Skills (agentskills.io) | Open spec. The example repository shows no repository-level licence, so don't copy skill texts from it. | **The format:** a folder with `SKILL.md`, front matter `name` (lowercase and hyphens, same as the folder, at most 64 characters) and `description` (what it does and when to use it, at most 1,024 characters), and loading in stages: descriptions at start, the body when chosen, files when needed. | None. It's a convention. |

### Document parsing

| Project | Checked | What we take | Cost |
|---|---|---|---|
| Tesseract (what we run) | installed with `eng` and `osd` only (`tesseract --list-langs`) | **Do first:** install the German language data (`tesseract-lang`). It needs Saif's OK because it is an install. Until then umlauts and "12 O 345/26" break in scanned PDFs and in the planned screen OCR. Add a rule that repairs `0`/`O` inside court file numbers. | The German data file alone is small (tens of MB, from memory); the Homebrew `tesseract-lang` package brings every language, a few hundred MB. No speed change. |
| PaddleOCR | Apache-2.0, 94k stars, v3.8.0 (3 Dec 2026). PaddleOCR-VL is a model under 1B with an official GGUF that runs in llama.cpp. | **After the hackathon:** the candidate to replace Tesseract, because it runs on the llama-server we already have. GLM-OCR (0.9B, MIT, GGUF) is the same class and fills a JSON schema. Bench both on the demo photos before choosing. | A fifth model, about 1 GB. Not before the demo. |
| Docling | MIT, 72k stars, v2.157.0 (8 Dec 2026) | Nothing now. Later for tables in long PDFs (bank statements, Nebenkostenabrechnung). | A PyTorch stack and a large install (from memory). |
| Marker | v2.2.1 (7 Dec 2026). The snapshot says Apache-2.0; I remember GPL code and restricted weights. Treat the licence as unclear. | Nothing. | — |
| MinerU | 4.4.4, licence "not identifiable" on GitHub (custom) | Nothing. | — |
| olmOCR | Apache-2.0, v0.4.27 | Nothing. A 7B-class model is too heavy beside our stack. | — |

### Local stacks

| Project | Checked | What we take | Cost |
|---|---|---|---|
| paperless-ngx | GPL-3.0, v3.6.0 | **Ideas:** the watched "consume" folder (already `POST /watch` in BRAIN_HUB) and matching rules per correspondent. No code (GPL). | — |
| paperless-gpt | MIT, v0.31.0 | **Idea:** model suggestions wait for a human to accept them. That is our Approve button. | — |
| paperless-ai | MIT, v4.9.3 (from the repo's search-bench notes) | Already used in v1. | — |
| Khoj | AGPL-3.0, v2.0.0-beta.28 | **Idea:** scheduled automations, our morning run. No code (AGPL). | — |
| Ollama | MIT, 190k stars, v0.40.21 (4 Dec 2026) | Nothing. We need llama-server directly for draft heads, slots and JSON schema. | — |
| AnythingLLM | MIT, 69k stars, v1.20.0 | Nothing. | — |
| Open WebUI | v0.14.0, custom licence with a branding clause | Nothing. | — |
| LM Studio | memory: closed-source app | Nothing. | — |

### AMD

| Project | Checked | What we take | Cost |
|---|---|---|---|
| Lemonade Server | Apache-2.0, last tag `v2026.50.10` (9 Dec 2026). OpenAI-compatible. Back ends: llama.cpp on Vulkan, ROCm, Metal and CPU; FastFlowLM on the NPU; whisper.cpp. AMD's own guides use a different version numbering (11.x), so don't quote a version on stage. | **The one integration worth doing:** point `PAPIERKRAM_CHAT_URL`, `PAPIERKRAM_EXTRACT_URL` and `PAPIERKRAM_EMBED_URL` at Lemonade. Our code doesn't change. | 30 minutes if a Ryzen AI laptop is in the room. Claim only what was tried. |
| FastFlowLM | v1.0.15 (7 Dec 2026). Runtime MIT; the NPU kernels are closed binaries, free for commercial use. Vendor numbers on the XDNA2 NPU: Qwen3.5-2B decodes at 28.9 tok/s and prefills at 626 to 1,443 tok/s; Qwen3.5-4B at 15.9 tok/s (20.1 on Strix Halo, 42.8 on tool calls with a draft model). | **The argument:** our split (2B background brain, 4B talking) is the NPU/iGPU split of an AI PC. From those vendor numbers, a 400-token extraction would take about 14 s on the NPU, in the background, while the GPU stays free for chat. That is an estimate, not something we measured. | — |
| GAIA | MIT, v0.28.0 (10 Dec 2026). Agent framework with MCP, memory and skills as `SKILL.md`. | **Compatibility:** our skill folders use the same convention, and the later MCP server lets a GAIA agent query Papierkram. Say it only if someone loads one of our skills in GAIA. | — |

---

## 2. The proactive pipeline

**Recommendation: event-driven for everything a file causes, plus one scheduled morning run that re-ranks and escalates without a model. Every new file also re-checks the open cards it touches, so a moment fires whichever file arrives second.**

### 2.1 Where it hooks in

`ingest.process()` ends at step 9 with `events.publish({... status ...})`. v2 adds one call there, `proactive.after_ingest(item_id)`, in a new module `papierkram-api/papierkram/proactive.py`. It runs in the same worker thread, so the upload still returns in under a second and the `ready` event is not delayed. The rules pass is the exception: it must run earlier, right after step 5 (`extract.verticals()`), so the corrected facts are what gets stored, filed and embedded.

### 2.2 Step 1, the rules pass (new `rules.py`, called from `ingest.process()` after step 5)

It gets the 2B's verticals and the text and returns corrected verticals. Each rule exists because of a failure seen in `data/reports/due-soon-2026-12-11.md` or in the expat test.

| Rule | Example from our test data | Fixes |
|---|---|---|
| Relative deadline: "binnen / innerhalb (einer Frist) von N Tagen / Wochen / Monaten nach Zustellung / Zugang / Erhalt" + anchor ("Zugestellt am …", else the letter date) | Landgericht: two weeks after service on Wed 09.12.2026 gives **Wed 23.12.2026**, not 17.12 | wrong court deadline |
| Weekday and ordinal phrases in transcripts, resolved from the file's date, never from today | "by Monday" in a memo of Thu 10.12 gives Mon 14.12.2026 (v1 said 01.12); "on the sixteenth" gives 16.12.2026 | wrong and invented dates from voice memos |
| Grounding: keep a deadline only if its date is written in the text in some format or was computed by a rule; drop any deadline equal to today unless today's date is in the text | "HbA1c-Kontrolle" and "settlement meeting" on today's date; licence-file clauses | invented deadlines |
| Weekday check: "Dienstag, 12.01.2027" must be a Tuesday | catches OCR and model date slips | silent date errors |
| Amounts by regex, and which one is due (same line as "bis spätestens", "überweisen", "Gesamtbetrag", "Offener Betrag") | 63,08 Euro by 15.12.2026; 55,08 + 8,00 = 63,08 is verified | the amounts the 2B drops (it got 1 of 7; rules got 7 of 7 in the analysis note) |
| Payee block: IBAN, "Empfänger", "Verwendungszweck" by regex from `full_text` (the verticals hold the IBAN masked) | Beitragsservice, reference 492718305 | payment slots; role mix-ups ("8.400 € to Schneider") because the payee is the name next to the IBAN |
| Paid state: "dankend erhalten", "bereits bezahlt", "per Karte erhalten", "wird abgebucht", "SEPA-Lastschrift" | moving invoice: paid by card on 02.09 | a payment draft for a paid invoice |
| Appointments: date + time + place become their own kind | "12.01.2027, 09:30 Uhr, Raum 214"; "16.12.2026, zwischen 08:00 und 12:00" | the schema has deadlines but no appointments |
| `Label: value` lines become facts | "Religion: römisch-katholisch (rk)", "Konfession: rk", "Versichertennummer: N184402917" | memory (section 3) |

Two prompt changes go with it. Take "Today is {today}" out of `extract.system_prompt()`: extraction describes the document, and date arithmetic is code. And ask for money in the same call as deadlines, as the analysis note already recommends.

Cost: about 10 ms per file. It is also the first thing to build, because every later step shows these numbers to the user.

### 2.3 Steps 3 to 6: route, draft, check, revisit

Routing and the skill format are in section 4, the memory step in section 3. The drafts worth making, in the order I'd build them:

| # | Draft (skill) | Model | What the card holds | Hand-off when approved |
|---|---|---|---|---|
| 1 | Payment (`pay-invoice`) | none | payee, IBAN, amount, reference, due date, why (one line), the sum check | copy fields; GiroCode QR to scan with the banking app; `.ics` |
| 2 | Calendar entry (`add-to-calendar`) | none | date, time, place, a reminder 7 days before, for court deadlines a "Vorfrist" | one-event `.ics` (extend `manage.deadlines_ics()`) |
| 3 | Checklist (`appointment-checklist`) | 2B confirms the matches, about 2 s | each required document: have it (with link), missing, or bring the original | print or PDF; ticks itself as files arrive |
| 4 | Reply letter (`reply-letter`: send documents, ask for more time, short notice) | 4B, at most 80 words inside a template | German letter, an English reading aid underneath, reference number filled in, attachments chosen | copy, `mailto:`, PDF |
| 5 | Explanation (`payslip-explain`) | none, or one 4B sentence | what changed and why, with the files that explain it | — |
| 6 | Folder for the advisor (`tax-folder`, `handoff-pack`) | none | the files and totals collected so far, the deadline | ZIP through the existing `GET /export` |
| 7 | Deadline entry for a law firm (`fristen-entry`) | none | Frist, Vorfrist, the rule and the anchor it was computed from, a second-check box | calendar, `case.md` |

Not worth making: anything that sends by itself, form filling on websites, bank transfers through an API, and drafts for files that are only for the record (the moving invoice gets a line in the tax folder, not a card of its own).

**Checks** run on every draft before it is shown. A failed check never hides the card. It sets `status: "blocked"` and the card says which check failed.

| Check | Rule |
|---|---|
| `numbers_in_sources` | every amount, date and id in the body appears in the slots or in a quoted source passage |
| `iban_mod97` | the IBAN passes the checksum; if not, no QR code |
| `sum_matches` | parts written in the letter add up to the total |
| `weekday_matches` | a written weekday fits its date |
| `payee_near_iban` | the payee's name stands within three lines of the IBAN |
| `not_paid` | no paid marker in the file, and no booking line (date + payee or reference + amount) in a linked bank statement |
| `due_in_future` | else the card says "overdue since …" |

**Revisit** is what makes it feel alive. After every ingest, `drafts.revisit(item_id)` looks at the open drafts whose case or links include the new file and re-runs their slot fillers and checks. It is code only: a checklist gains a tick, a payment card gains "no payment in the November statement", an appointment gains "same day as …". If the body text has to change, the draft is rewritten in the background.

### 2.4 Where it shows, and approve / edit / send

- **Web app:** the due-soon panel planned in BRAIN_HUB row 5 becomes the **Today** panel. A card is a due-soon row with a draft attached. Sort by due date, then urgency. One React component, `DraftCard`, 360 px wide so the floating assistant can reuse it.
- **Floating assistant:** the bubble's badge is the number of open cards; the panel shows the top three. The "What's this?" flow returns the open cards of the matched files (section 8).
- **Chat:** `get_deadlines` (switched to `/due-soon`, as BRAIN_HUB says) lists the same cards. `manage_draft` shows or revises one.
- **Buttons** (REST, per BRAIN_HUB rule 3): Approve (marks the card done, marks the deadline done through the existing `POST /items/{id}/deadlines/done` logic, produces the hand-off), Edit (the body is a text area; the user's edit is kept and never overwritten by a later rewrite), Snooze, Dismiss, and "Ask about this" (opens the chat with `open` set to the file).
- **States:** `ready`, `blocked` (a check failed), `stale` (an input changed, being rewritten), `approved`, `dismissed`.

Proposed contract (goes into `ARCHITECTURE.md` and `papierkram-web/lib/brain.ts` before the code, per `AGENTS.md`):

```ts
export type DraftCard = {
  draft_id: string; item_id: string; case_id: string | null;
  skill: string;                         // "pay-invoice", "reply-letter", …
  status: "ready" | "blocked" | "stale" | "approved" | "dismissed";
  title: string; why: string;            // "Pay 63,08 € to Beitragsservice" / "Reminder of 10.11; no payment in your November statement"
  due: string | null; urgency: "none" | "low" | "high" | "overdue";
  slots: Record<string, string | number | null>;          // amount, iban, reference, payee, date, time, place …
  body: string | null; gloss: string | null;              // the letter, and the reading aid in the user's language
  checklist: { label: string; state: "have" | "missing" | "bring" | "partial"; item_id?: string; note?: string }[] | null;
  checks: { name: string; ok: boolean; note?: string }[];
  sources: { item_id: string; title: string; why: string; quote?: string }[];
  outputs: ("copy" | "ics" | "mailto" | "pdf" | "qr" | "zip")[];
  updated_at: string;
};
```

Routes, in a new router module included in `api.py` like `manage.router`: `GET /drafts?status=open`, `GET /drafts/{id}`, `PATCH /drafts/{id}` (body, slots), `POST /drafts/{id}/approve`, `POST /drafts/{id}/dismiss`, `POST /drafts/{id}/revise {instruction}`, `GET /drafts/{id}.ics`, `GET /cases`, `GET /cases/{id}`, `GET /skills`.

SSE: `/events` sends unnamed `data:` lines today and `lib/ingest-store.ts` reads them with `es.onmessage`. Send drafts as a **named** event (`event: draft`), so the existing handler ignores them and the new store listens with `addEventListener("draft", …)`.

### 2.5 The seven expat moments on this pipeline

| Moment (`DEMO_EXPAT.md`) | Trigger | Links used | Skills | Model time |
|---|---|---|---|---|
| Broadcasting fee | #9 reminder | reference id 492718305 to #6; later #15 through the payee name | `pay-invoice`, `add-to-calendar` | 0 s |
| …then the statement arrives | #15 | revisit: no booking line to the Beitragsservice in November | card gains "no payment in your November statement" | 0 s |
| Blue Card checklist | #7 (loaded before the show) | the 7 numbered items against the brain | `appointment-checklist`: 4 have, payslips 1 of 3, passport "bring", photo missing | about 2 s (2B) |
| Church tax | #11 payslip | fact `religion = rk` to #3; rare word "Kirchensteuer" to #13 when it arrives | `payslip-explain` | 0 to 2 s |
| Insurer wants documents | #12 photo | reference id N184402917 to #5; "Gehaltsabrechnung" matched to #11 | `reply-letter` (send documents), due 18.12, photo missing | 0 s with the full template, 4 to 6 s with model prose |
| Plumber clash | #10, then #16 | same day: appointment 16.12 08:00 to 12:00 and "team offsite" on 16.12 | `reply-letter` (short notice: key by 15.12) | 3 s |
| Tax folder | #14 invoice | #13 through search (moving company ↔ Umzug, German/English expansion), #1 § 5 "erstattet keine Umzugskosten" | `tax-folder`; no payment card because the invoice says paid | 0 s |
| Masking | every file | — | `ingest.mask()` extended to Steuer-ID, Versichertennummer, SV-Nummer | 0 s |

Four things in the demo data and the expected answers need a decision by Gökhan:

1. **The demo IBANs fail the checksum on purpose** (`DE00…`). With `iban_mod97` the payment card would be blocked and show no QR code. Either keep that and say it on stage ("it refuses to make a QR code for an IBAN that fails the checksum"), or change the two payee IBANs to checksum-valid ones at a bank code that cannot exist, for example `DE09 0000 0000 0000 0000 01`. I'd change them: the first proactive moment should be clean.
2. **"It applies from the following month"** (church tax) is in the expected answer but in none of the 16 files. The grounding check would remove it. Add the sentence to the chat export or drop it from the expected answer.
3. **"Deutschkurs 180 € maybe deductible"** is not in any file either. That knowledge belongs in the `tax-folder` skill as a short human-written list of typical categories, and the card should say "ask your tax advisor", not "deductible".
4. **The statement says "Keine Lastschrift des Beitragsservice"**, a sentence that contains the payee's name. A naive "payee appears in the statement, so it's paid" check gets this backwards. `not_paid` must match booking lines only (date, text, amount). And the card should say "no payment in the November statement", which is what the file proves, not "you never paid".

---

## 3. Memory

**Recommendation: four small tables in the SQLite we have, filled by code at ingest. Links are typed, weighted and carry a reason. One Markdown file per case. The 2B writes one short summary when a file joins a case, about 2 s, in the background. No graph database, no vector database, no model call per fact.**

### 3.1 Why v1 misses the church-tax connection

The cause is visible in `understand._related()`:

```python
SELECT DISTINCT f2.id FROM facets f1 JOIN facets f2 ON f1.norm=f2.norm AND f2.id<>f1.id
WHERE f1.id=? AND f1.facet IN ('ref','orgs','people') AND length(f1.norm)>=4 LIMIT 6
```

1. **The owner's name links everything.** Every letter names Priya Nair, so the six slots fill with whichever six files SQLite returns first. On the live household brain I saw the same thing: the Finanzamt reminder is "related" to the electricity bill and the Blue Card letter only through "Max Mustermann".
2. **No ranking and no reason.** A shared reference number counts the same as a shared first name.
3. **Titles only.** `context()` returns `related` as id, title, category and date, and `fmtFile()` in `route.ts` prints one line: "Linked files (same people, offices or ids)". To use a linked file the 4B has to spend another tool step, and it has no hint which one matters.
4. **Nothing connects by meaning.** The registration says "Religion: römisch-katholisch (rk)". It shares no reference number and no organisation with the payslip, and no word with the question "why church tax".

### 3.2 The tables (added to `store.SCHEMA`; set `meta.schema` to 2)

```sql
CREATE TABLE facts (            -- append-only; a newer fact points back with superseded_by
  fact_id INTEGER PRIMARY KEY, id TEXT,          -- source file
  subject TEXT,                 -- 'self', an entity norm, or a case id
  key TEXT, value TEXT, norm TEXT,               -- key after the alias map, value normalised
  start INT, stop INT,          -- character span in files.full_text: the proof
  as_of TEXT, superseded_by INTEGER);
CREATE TABLE links (src TEXT, dst TEXT, kind TEXT,   -- ref | fact | org | person | term | same_day
  why TEXT, weight REAL, passage TEXT,           -- "same Beitragsnummer 492718305" + the lines that show it
  PRIMARY KEY (src, dst, kind));
CREATE TABLE cases (case_id TEXT PRIMARY KEY, kind TEXT,   -- ref | org | topic
  title TEXT, key_norm TEXT, counterparty TEXT, status TEXT,
  summary TEXT, summary_at TEXT, opened TEXT, last_event TEXT, md_path TEXT);
CREATE TABLE case_files (case_id TEXT, id TEXT, why TEXT, PRIMARY KEY (case_id, id));
CREATE TABLE drafts (draft_id TEXT PRIMARY KEY, id TEXT, case_id TEXT, skill TEXT, status TEXT,
  title TEXT, why TEXT, due TEXT, slots_json TEXT, body TEXT, gloss TEXT, user_edited INT DEFAULT 0,
  checks_json TEXT, sources_json TEXT, inputs_hash TEXT, created_at TEXT, updated_at TEXT);
ALTER TABLE deadlines ADD COLUMN kind TEXT DEFAULT 'deadline';   -- deadline | payment | appointment
ALTER TABLE deadlines ADD COLUMN time TEXT;
ALTER TABLE deadlines ADD COLUMN basis TEXT;                      -- "2 Wochen ab Zustellung 09.12.2026 (§ 276 ZPO)"
ALTER TABLE deadlines ADD COLUMN source TEXT DEFAULT 'model';     -- model | rule
```

One trap: `ingest.process()` inserts deadlines by position (`INSERT INTO deadlines VALUES (?,?,?,?,0)`, line 326). With new columns that statement must name its columns.

There is no `entities` table. The people and organisations are already in `facets`; the only thing missing is knowing who the owner is. That is one row in `meta` (`self` = the person norm that appears in the largest share of files, or set by hand; for a law firm, the firm and its lawyers).

### 3.3 How a file gets linked (`memory.link(item_id)`, called from `proactive.after_ingest()`)

| Kind | Rule | Weight | Expat example |
|---|---|---|---|
| `ref` | same `ingest.norm_id()` of a reference id with at least 5 characters and one digit; in court file numbers `O` and `0` are treated as equal | 1.0, joins the case | reminder #9 ↔ registration #6 (492718305); insurer #12 ↔ membership #5 (N184402917) |
| `fact` | same key and value among the `Label: value` facts, after a small alias map (Religion = Konfession; Steuer-ID = Identifikationsnummer = IdNr; Versichertennummer = KV-Nr; Aktenzeichen = Az. = Geschäftszeichen = Vorgangsnummer) | 0.9 | payslip #11 `rk` ↔ registration #3 `(rk)`; payslip ↔ tax-ID letter #4 |
| `org` | same sender or organisation, but not the owner and not one seen in over 30% of files | 0.6, joins an organisation case | Hausverwaltung Spreeblick: #2, #8, #10 |
| `person` | same person, but never the owner | 0.4 | witness Petra Albers in the law-firm set |
| `term` | **one extra call to the existing `search.search()`** with the new file's title, keywords and rare words as the query; keep the top 5 above the floors already calibrated in `search.py`; the reason is the shared rare word | 0.3 to 0.5 | payslip #11 ↔ chat #13 ("Kirchensteuer", in 2 files); invoice #14 ↔ chat #13 (moving company ↔ Umzug through the German/English expansion and the dense vectors) |
| `same_day` | two dated entries on one date from different files | flag only | plumber #10 and offsite #16 on 16.12.2026 |

"Rare words" come free from SQLite: an `fts5vocab` table over `files_fts` gives the number of files per word. I confirmed in an in-memory database that the `unicode61` tokeniser yields `kirchensteuer` and `rk` with a count of 2 for the three test sentences. That was the system Python (SQLite 3.54.1); check that the API's virtualenv has `fts5vocab` too.

Every link stores its `why` and the `passage` (the lines around the shared number or word). Links are written in both directions, and `term` links are recomputed for older files when a new file arrives, which is the single search call above seen from the other side.

**Cases.** A file joins a case when its strongest link is `ref` or `fact` on an id (weight 0.9 or more), or `org` with the same counterparty. Otherwise it stays without one, which is fine. Topic cases ("Tax return 2026", "Blue Card appointment 12.01.2027") are opened by skills, not by the linker. For the expat set that gives: Rundfunkbeitrag 492718305; Krankenkasse Spree N184402917; Hausverwaltung Spreeblick; Nordlicht Software (employment); Blue Card LEA-2026-0471-BK; Tax return 2026.

**The profile** is the set of current `facts` with `subject = 'self'`: religion rk (registration, 14.09.2026), Steuer-ID, Versichertennummer, IBAN, address, employer, net salary, rent. It is a query, not a table. It is how "the person" is remembered, and it answers "what's my tax ID?" without a search.

**The case file** is `brain/_cases/<slug>.md`: a timeline written by code (one line per file: date, title, what it changed), the open cards, and a summary of at most 120 words. The 2B rewrites the summary when a file joins (old summary + the new file's card in, about 350 tokens; 160 tokens out; about 2 s at 95 tok/s), after the drafts are done. The user can open and edit the file, like a digest.

### 3.4 What changes in the code that answers questions

- `understand._related()` is replaced by a read of `links`, ordered by weight, returning `why` and `passage` with each file.
- `understand.context()` adds, per file, `case` (title, summary, open cards) and the linked passages. The passage is the one that contains the reason for the link, not the best match for the question. That is what brings "Religion: römisch-katholisch (rk)" into an answer about church tax.
- `fmtFile()` in `route.ts` prints them: `Linked: f_ab12c "Anmeldebestätigung" (same Konfession: rk): "Familienstand: ledig  Religion: römisch-katholisch (rk)"`.

After that, one `read_files` call on the payslip gives the 4B the payslip, the registration line and Lukas's two chat lines together. The model no longer has to find the connection; it reads it.

### 3.5 What the model sees, and how many tokens

| Step | Model | Input | Output | Memory in the prompt |
|---|---|---|---|---|
| Extraction | 2B | 585 system + the document (about 300 to 1,200) | 250 to 400 | **None, on purpose.** Memory in the extraction prompt would let old facts leak into new files. |
| Router tie-break (rare) | 2B | about 400: the card and 2 or 3 skill descriptions | 20 | none |
| Checklist match | 2B | about 500: the items and two candidate titles each | 120 | none |
| Case summary | 2B | about 350: old summary + new card | 160 | the case |
| Letter draft | 4B | at most 1,750: system 250, skill body 400, profile 150, case summary 150, slots 200, source passages 600 | 150 (+130 for the reading aid) | profile + one case |
| Chat, `read_files` | 4B | per file about 250 facts + up to 700 text; **new:** 3 linked passages of 150 each and a case summary of 150 | — | links + case, at most 600 extra tokens, about 1 s of prefill |
| Chat, system prompt | 4B | static part and the 8 tools first; then the profile (150), open file, language, screen context | — | profile, at the end so the cached start survives |

### 3.6 Memory from chats

Files are the memory. Things the user says ("I already paid that", "I'm away on the 16th") should become `facts` too, with the chat message as their source. I'd do it without a tool: after a chat turn, the 2B reads the **user's** message only (never the model's own answer) and returns `{durable, note, about}` under a schema, in the background, about 1 s. The user sees a "Noted: …" chip with undo. This is after the hackathon. In the demo, Priya's voice memos already play this role, and they are files.

---

## 4. Tools and skills that plug in by themselves

**Recommendation: a skill is a folder of data in the Agent Skills format. The backend finds the folders at start, checks them and embeds their descriptions. A three-stage router picks skills per file without a big model. Skills are never chat tools. The chat model keeps the 8 tools of `BRAIN_HUB.md`. No MCP in the product's own path.**

### 4.1 The skill folder

```
papierkram-api/skills/
  pay-invoice/
    SKILL.md
  reply-letter/
    SKILL.md
    send-documents.de.md        # templates with {{slots}}
    more-time.de.md
    short-notice.de.md
  appointment-checklist/
    SKILL.md
    documents.tsv               # "Gehaltsabrechnung | payslip, Entgeltabrechnung, Lohnabrechnung | file"
                                # "Reisepass        | passport                               | bring"
```

```markdown
---
name: pay-invoice
description: Prepare a bank transfer for an invoice, fee notice or payment reminder. Use when a document asks the reader to pay an amount by a date and names an IBAN, and it is not already paid or collected by direct debit.
metadata:
  requires: has_amount_due, has_payee_iban, not_paid
  slots: payee, iban, amount, reference, due
  checks: numbers_in_sources, iban_mod97, sum_matches, payee_near_iban, not_paid
  model: none
  outputs: copy, qr, ics
  priority: 90
---
(body: what the 4B should write and how, read only when model is not "none")
```

- `name` and `description` follow the spec, and our keys sit under `metadata` as plain strings. So the folder stays valid for other tools that read Agent Skills, GAIA included.
- The front matter is `key: value` lines with one level of indent. A 15-line parser reads it; the API has no YAML library and doesn't need one. Templates are filled with a plain `{{slot}}` replace.
- **`requires`, `slots` and `checks` are names of functions in our code** (`papierkram/skillkit.py`: predicates, slot fillers, checks). A skill folder holds no code. That keeps "drop a folder in" safe, and a typo in a name disables that one skill with a clear line in `/system` and `/skills`.
- German paperwork knowledge lives in the skill, written by a person: which documents satisfy "Nachweis der Krankenversicherung", what typical tax-deductible categories are, the fixed sentences of a formal letter. The model supplies language, not knowledge.

`skills.load()` runs in `api.lifespan`: scan, validate (name equals folder, description present, every named function exists), embed all descriptions in one `embed.texts()` batch (a few ms), keep them in memory. `POST /skills/reload` does it again without a restart.

### 4.2 The router (`skills.route(item_id)`)

| Stage | How | Time | Decides |
|---|---|---|---|
| 1. Predicates | each skill's `requires` on the verticals, facts and links | under 1 ms | most cases: `pay-invoice`, `add-to-calendar`, `appointment-checklist`, `payslip-explain` |
| 2. Embedding | cosine between the file's `text` vector (already made in step 8) and each remaining skill's description vector, with a floor and a margin, like `FLOORS` and `MARGIN` in `search.py` | under 5 ms | `reply-letter` and its variant, the long tail |
| 3. 2B with a JSON enum | only when two skills are within the margin or the best is just above the floor. Prompt: the card and the candidate descriptions. Schema: `{"skill": {"enum": [candidates…, "none"]}}`, built per call, so the model can't name a skill that doesn't exist | about 1 s | ties |

At most three skills per file; `priority` orders them. A file with no match gets no card, which is the right result for most files.

### 4.3 Keeping the 4B's tool list small

I accept the tool budget of `BRAIN_HUB.md` §4: the six tools of today plus `get_case_memory` and `manage_draft`. Three rules keep it working:

1. **Skills are not tools.** Ten skills add zero tool schemas. The model reaches them through one tool, `manage_draft`, whose `skill` argument is an enum filled from `/skills`.
2. **The same 8 tools, byte for byte, in every request** from every client. `makeTools(ctx)` builds the tools per request today. In chat templates the tool schemas sit at the very start of the prompt, so a list that differs between the web app and the bubble would throw away the cached prefix each time (several thousand tokens at about 600 tok/s, so 3 to 8 s). The agy report shows what that costs: with too small a prompt cache the first token took 9 s.
3. **Case context arrives inside `read_files`** (section 3.4), so most "connect these" questions need no extra step. `get_case_memory` is for questions that name a case ("what's going on with the Blue Card?").

### 4.4 MCP or not

Not in the product's own path, for three reasons. Our tools are function calls inside one process, and MCP would add a process boundary for nothing. MCP's strength is other people's tools, which "nothing leaves the laptop" rules out by default. And a 4B can't choose well among dozens of tools. After the hackathon, a small read-only MCP server over the brain is worth an afternoon: it lets GAIA, or any local assistant, ask Papierkram. That is MCP pointing outward, opt-in.

---

## 5. Lean, fast, optimised

**Recommendation: three model calls per file at most (vision when it's a photo, extraction, and one optional letter). Everything else is code and one search. Apply the agy flags before building, order every prompt from stable to changing, and keep the tool list fixed.**

### 5.1 Latency budget per step

Speeds are the measured ones from `INFRA.md`, the live timings of `GET /items/f_dcpsg`, and the agy report.

| Step | Does it | Today (live flags) | With the agy flags | Does the user wait? |
|---|---|---|---|---|
| Upload: hash, save, quick text, first vector | code, EmbeddingGemma | 0.7 s (measured 0.74) | same | yes, the only step |
| Words: Tesseract, pdftotext, Moonshine | helpers | 0.2 to 0.4 s per page; 1.4 s for a 20 s memo | same | no |
| Read the page (photos, scans) | 4B vision | 7 to 13 s (measured 10.5) | same | no |
| Extraction, two calls | 2B | 9.4 s (measured 4.8 + 4.6; range 9 to 21) | 4.1 s median, 5.7 s worst (both calls in parallel) | no |
| Rules | code | 0.01 s | same | no |
| Store, full text index, re-embed | code, EmbeddingGemma | 0.2 s | same | no |
| Link: facts, ids, one search | code | 0.05 to 0.15 s (a search is 13 to 125 ms) | same | no |
| Route | code; 2B on a tie | under 0.01 s; +1 s on a tie | same | no |
| Payment and calendar drafts, checks | code | under 0.05 s | same | no |
| Checklist: 7 lookups + 2B confirm | code, 2B | 0.5 s + 2 s | same | no |
| Letter: 850 to 1,500 new prompt tokens at about 600 tok/s, 150 tokens out at 51 tok/s | 4B | 4.5 to 5.5 s; +2.5 s for the English reading aid | 3 to 4 s (the report measured 74 to 109 tok/s) | no for the top card; yes on click for others, streamed |
| Revisit open cards | code | under 0.5 s | same | no |
| Case summary | 2B | 2 s, last | same | no |

| File | Card with code drafts, today | tuned | With a letter, today | tuned |
|---|---|---|---|---|
| Text PDF (the reminder, #9) | about 11 s | about 6 s | about 16 s | about 9 s |
| Phone photo (the insurer, #12) | about 21 s | about 16 s | about 27 s | about 20 s |
| 20 s voice memo (#16) | about 12 s | about 7 s | — | — |

The budget I'd hold the build to: a text file shows its card within 12 s today and 6 s tuned; a photo within 25 s and 17 s; a letter adds at most 6 s; no single file takes longer than 30 s end to end; a chat answer with case context costs at most 1 s more than today; the screen-context call stays under 1 s (the cards lookup adds about 5 ms).

Eight files dropped at once (#9 to #16: six text files, two images, one memo) need about 98 s of worker time today and 55 s tuned. With two workers that is about 50 s and 28 s, plus up to two letters. On stage, drop them one at a time.

### 5.2 Background, or on click

| Background at ingest | On click |
|---|---|
| rules, links, cases, routing | rewriting a draft from an instruction ("more polite", "in English") |
| all code-only drafts and their checks | prose for second and third skills of a file |
| prose for the top skill, only when the card is due within 14 days or urgency is high | the hand-off (PDF, ZIP, `.ics`) |
| revisit of open cards | a look at a screenshot with the 4B (BRAIN_HUB §6: only when asked) |
| case summary, last | |
| the morning run: re-rank, escalate cards due within 3 days, "appointment in 7 days", "December payslip still missing". No model; `due_soon(advice=1)` stays optional at about 5 s | |

The 4B has two slots. Vision and drafts share **one** of them through a semaphore in the API, so a chat request always finds the other free. Order: chat, then vision, then drafts.

### 5.3 Prompt cache and prefix reuse

1. **Extraction** already puts the document first and the task last, so the card call and the details call share a prefix. Keep it. Removing "Today is {today}" also stops the daily change of that prefix.
2. **Chat:** the 8 tools and the static rules first and identical for everyone; then the things that change, in this order: profile, open file, language, `client: "bubble"` rules, screen context. Today `SYSTEM(ctx)` mixes them.
3. **Drafts:** static system (250 tokens), skill body, profile, case, slots, passages, task. Two letters of the same skill then reuse 650 tokens.
4. **Order is all we have.** The agy report found `--cache-reuse` gives nothing with these models, and that a prompt cache of 512 MiB is a cliff (9 s to first token), while `--cache-ram 1024 -ctxcp 8` keeps 80 of 80 QA checks.
5. **Apply the agy flags first.** Chat 9.6 GB to 1.9 GB, extraction 2.7 GB to 0.8 GB and 8.9 s to 4.2 s per file, the four models 13.9 GB to about 4.1 GB. It is the largest speed-up available and costs no code. It needs Saif's yes and about a minute of downtime, which also drops the shared tunnel, so do it now or after the demo, not in between.

### 5.4 Which model does which job

| Model | Jobs | Why |
|---|---|---|
| Code | dates, sums, IBAN, QR, `.ics`, grounding, masking, linking, paid check, clash, most drafts | exact, instant, explainable |
| EmbeddingGemma 2 | search, the linking query, skill routing, checklist matching, screen matching | 5 ms per text, already loaded |
| Qwen3.5-2B (`:8081`) | extraction as today; router tie-break; checklist confirm; case summary; later the chat-note detector | 95 tok/s, reliable under a JSON schema |
| Qwen3.5-4B (`:8080`) | vision, chat with tools, letter prose | 51 tok/s, the only one that writes for the user |
| Qwen3.5-9B | not at the demo. Later: "polish" on click for long legal letters, if the 4B fails a German test set | 33 tok/s, 7 GB; it would not fit a 16 GB AI PC beside the rest |

The 4B's German is the quality risk. The template carries the formal skeleton (subject line, salutation, closing, the standard sentences); the model writes at most 80 words into one slot; `numbers_in_sources` rejects a body with a number that isn't in the slots; one retry, then the template alone.

### 5.5 Precompute at ingest, batch where it's free

- At ingest: facts, links with their passages, case membership, appointments, paid state, draft slots, checks, the case timeline.
- At start: skill description vectors (one batch).
- Batches: embeddings already go in 64s; the 7 checklist items are one `embed.texts()` call; card and details extraction run in parallel on two slots (agy `two_call_par`).
- On click: only prose.

### 5.6 What must not be added

A vector database or a graph database. An agent framework or a planner loop. A model call per memory write. MCP in the request path. A fifth model server before the demo. A reranker (not benchmarked here). A per-request or per-client tool list. Memory in the extraction prompt. Auto-send of anything. Polling loops. A YAML or template library. Skill folders that contain code. Any cloud fallback.

Memory cost of all of v2: six small tables and one 768-number vector per skill. In practice, nothing.

---

## 6. Winning the hackathon

**Recommendation: tell one person's December. Priya drops letters she can't read, and each time the answer is already there, built from files of the last three months. One phone photo carries the wow moment. Wi-Fi is off the whole time.**

### 6.1 Before the show

- Brain loaded with #1 to #8 (September and October), on the laptop that presents. The Blue Card checklist card already exists.
- Wi-Fi off and **the ngrok tunnel stopped**. "Nothing leaves the laptop" can't be said while a public URL serves the brain.
- One warm-up drop so both models have their prompts cached.
- A screen recording of a good run as the fallback.

### 6.2 The three minutes (a 2-minute cut for the played submission is marked)

| Time | On screen | Said | Files |
|---|---|---|---|
| 0:00 to 0:20 **[cut]** | A German letter photographed and pasted into a cloud chat, then the Wi-Fi icon switched off. | "Priya moved to Berlin in September. Every letter is in German, so she photographs it and asks a chatbot. That hands over her tax ID, her insurance number, her salary. And tomorrow the chat has forgotten it." | — |
| 0:20 to 0:50 **[cut]** | Drop the reminder #9. In about 6 to 11 s a card: "Pay 63,08 € by Tue 15.12. 55,08 + 8,00 late fee. Linked: your registration of 05.10, same Beitragsnummer." Transfer fields and QR. Then drop the bank statement #15: the card adds "No payment to the Beitragsservice in your November statement." | "She didn't ask anything. It read the reminder, found the registration from October by its number, and checked her bank statement." | #9, #6, #15 |
| 0:50 to 1:25 | Drop the payslip #11: card "114,44 € church tax each month, because your registration of 14.09 says rk", the registration line quoted. Drop the chat export #13: the card adds "Lukas, 05.12: you can leave the church at the Amtsgericht, about 30 €." On the Blue Card card, "payslips" moves to 1 of 3. | "A payslip, a registration form and a chat with a colleague. Three files, three months apart. That's the memory." | #11, #3, #13, #7 |
| 1:25 to 2:10 **[cut] the wow** | Drop the phone photo #12. While it reads (about 16 to 20 s): "This is a photo, in German, from her health insurer." Then the card: a finished German reply, English underneath, Versichertennummer filled in, the November payslip attached, due Fri 18.12. And one line in amber: "Passport photo missing. You also need it for your Blue Card appointment on 12.01." Click Approve: the letter as a PDF. | "The reply is written before she has understood the letter. And it knows the same missing photo will stop her appointment in January." | #12, #5, #11, #7 |
| 2:10 to 2:35 | Drop her voice memo #16. The plumber card (#10) flips: "You're at the offsite on Wed 16.12. Drop the key at Spreeblick by 15.12", with a two-line German e-mail. Optional: the bubble's "What's this?" on the reminder open in Preview shows the same payment card. | "She said it into her phone. It noticed the clash." | #16, #10 |
| 2:35 to 2:50 **[cut]** | Hold the key and ask: "What do I have to do before Christmas?" Three lines, spoken: 15.12 pay 63,08 €; 15.12 key to Spreeblick; 18.12 payslip and photo to the Krankenkasse. | — | cards |
| 2:50 to 3:00 **[cut]** | A digest with the Steuer-ID masked to its last four digits; `/system` with every address on 127.0.0.1. | "A chatbot would have seen all of this. Papierkram sent nothing. The same engine keeps a law firm's deadlines and a practice's letters, where sending data out is not allowed." | — |

The answer to "what do I have to do before Christmas" and the cards are the same rows of one table. That consistency is worth a sentence on stage.

### 6.3 The wow moment

One phone photo of a German letter. Twenty seconds later there is a finished reply with her insurance number in it, the right payslip attached, an English version underneath, and a warning about January. It uses vision, memory across four files, a skill and a check, offline, and nobody typed a question. If only one moment can be shown, show this one.

### 6.4 The AMD angle

1. **Small models on purpose.** A 2B does the background reading and a 4B does the talking. That is the split an AI PC is built for: a small always-on model on the NPU, chat on the iGPU. FastFlowLM publishes 28.9 tok/s for Qwen3.5-2B on the Ryzen AI NPU. Say "it is built to run that way", and say "it runs on" only for what was tried.
2. **Three environment variables.** Every model sits behind an OpenAI-compatible URL, so Lemonade Server replaces llama-server without a code change. If a Ryzen AI laptop is in the room, try it for 30 minutes and show the `/system` page.
3. **The whole stack in about 4 GB** with the agy flags. That fits a 16 GB laptop. Say it only once the flags are live and `/system` or Activity Monitor shows it.
4. **Skills are plain folders** in the format AMD's GAIA also reads.
5. **Local is the product, not a restriction:** § 203 StGB, § 43e BRAO, patient data. The reason to buy an AI PC and the reason to use Papierkram are the same reason.

If a judge asks "what if the model gets a date wrong?": dates and amounts are not the model's job. Code computes them, every number on a card points at the line it came from, and a card with a failed check says so.

---

## 7. Build plan

**Recommendation: two tracks. Today, a thin slice in the web app that makes the demo true. Afterwards, the full v2 in about three working days.**

### 7.1 Today: 14:30 to 17:00

Freeze at 16:30, record and hand in before 17:15.

| When | Saif (backend) | Lily | Matteo | Floating-app builder | Gökhan |
|---|---|---|---|---|---|
| 14:30, 10 min, everyone | Agree the `DraftCard` JSON and the named SSE event from section 2.4. Put a mocked `GET /drafts` answer with the three expat cards in the repo. Decide now: agy flags yes or no. | | | | |
| to 15:15 | **A1 rules pass** + unit tests on six demo texts (court letter, reminder, insurer, two memos, moving invoice) | Drop zone (BRAIN_HUB row 4): overlay, upload, progress chips | `DraftCard` from the mock: payment variant | Bubble and panel with `useChat` (row 6), badge from `/drafts` | Second brain on `:8766` with #1 to #8. Note today's answers to the 9 questions. Decide the IBAN and the two expected-answer fixes (section 2.5). |
| to 15:50 | **A2 links:** `facts` from `Label: value`, `ref`/`fact`/`term` links, linked passages in `understand.context()`, `fmtFile()` | Today panel: list, sort, the `draft` event | Checklist and letter variants; Approve and Dismiss | "What's this?" through the existing `POST /ocr` and `GET /search` | Script, slides; re-run the 9 questions after A1 and A2 |
| to 16:30 | **A3 cards:** `drafts` table, `proactive.after_ingest()`, three cards as plain functions (payment, checklist, send-documents letter from a full template), `/drafts` routes, `get_deadlines` to `/due-soon` | Wire to the live `/drafts` | Hand-offs: copy and `.ics` | Cards in the panel | Rehearse on `:8766`; fallback screenshots |
| to 17:00 | Freeze. Tunnel off, Wi-Fi off. | | | | Record the 2-minute video, finish the PDF |

Saif's column has no slack. If it slips, cut in this order: model prose in letters (the full template is enough), the 2B confirm in the checklist, `term` links (keep `ref` and `fact`), the clash card.

Not today: the skill-folder loader (the three cards are functions; write their `SKILL.md` files anyway so the format is visible), the 2B router, case summaries and `case.md`, the two new chat tools, `/ingest/path`, `/watch`, `/screen/context`, the QR code unless a pinned library is agreed in the first ten minutes.

### 7.2 Afterwards: the full v2

| Phase | What | Owner | Hours |
|---|---|---|---|
| 1 | Rules pass complete, with the expected-answer sheets of all three demo sets as tests | Saif; Gökhan writes the sheets | 4 + 3 |
| 2 | Schema 2 with migration, `memory.link()`, cases, `case.md`, the 2B summary | Saif | 5 |
| 3 | `skillkit.py` (predicates, slot fillers, checks), skill loader, three-stage router, `/skills` | Saif | 4 |
| 4 | Seven skills with German templates; Gökhan reviews the German and the wording for households, law firm, practice | Saif + Gökhan | 5 + 3 |
| 5 | Drafts API, revisit, morning run | Saif | 3 |
| 6 | Chat: `get_case_memory`, `manage_draft`, prompt reorder, then the 80-check QA walk at 8 tools | Saif | 3 |
| 7 | Today panel, `DraftCard`, letter editor with reading aid, sources with quotes | Lily | 9 |
| 8 | Case view with timeline, checklist card, QR, `.ics`, `mailto:`, PDF | Matteo | 9 |
| 9 | Floating assistant: BRAIN_HUB rows 6 and 7, cards in the panel | floating-app builder | 6 |
| 10 | Memory from chat messages; read-only MCP server; Lemonade on AMD hardware | Saif | 2 + 1 + 2 |
| 11 | Pitch, the three demo stories, user test with one expat and one law-firm clerk | Gökhan | 4 |

About 29 hours of backend, 18 of web frontend, 6 for the assistant, 10 for data and pitch.

### 7.3 Risks

| Risk | What I'd do |
|---|---|
| A card shows a wrong date or amount | Rules first; grounding; `basis` shown on the card; `source: model` deadlines without a text match are dropped |
| A wrong link | Weights; the reason and the quoted passage on the card; an "unlink" button that writes a negative row |
| "Paid" or "not paid" claimed wrongly | Booking lines only; say what the statement covers |
| The 4B writes stiff or wrong German | Templates; 80 words; number check; fall back to the template |
| Eight files on stage take a minute | One at a time; warm-up; agy flags |
| Restart for the flags breaks teammates' work | Do it at 14:30 or after the demo |
| The 8-tool list lowers tool accuracy | Add the two tools only after the QA walk passes; today's demo doesn't need them |
| English-only Tesseract | Photos go through the 4B, so the demo is safe; scanned PDFs and screen OCR are not. Install German data when Saif agrees |
| "Nothing leaves the laptop" with the tunnel up | Tunnel off for the recording; say "on the laptop" not "offline" if it must stay up |
| The demo data contradicts the checks (IBAN, two claims) | Gökhan's three decisions in section 2.5 |
| Advice that reads as legal or medical | Skills say what a letter asks and what the files show. Court deadlines carry "check before relying on it" and a second-check box. For practices, organise and retrieve only |
| Personal files in the brain | Test data only; `/ingest/path` roots default to `demo-data*` |

---

## 8. How this fits `BRAIN_HUB.md`, and what I'd change there

I'd build on it as it stands: one hub, one agent in `route.ts`, the model only proposes, the 8-tool budget with `get_case_memory` and `manage_draft`, `get_deadlines` moving to `/due-soon`, screen context in the request and not as a tool, edits and trash as buttons. The changes I'd make:

| Where | Change | Why |
|---|---|---|
| **§8 row 8** ("v2 proactive … needs row 1") | **It doesn't need row 1.** Drafts hook into `ingest.process()`, which every way of adding a file shares, so `/ingest/path` and `/watch` are not a prerequisite. What it does need is missing from the list: the **rules pass**, as its own row before everything else. | A card is only as good as its date and amount. |
| **§8 row 8** | Split it: 8a rules (0.6 h today), 8b links and linked passages (0.6 h), 8c drafts table, routes, three cards (0.7 h), 8d the two chat tools (0.75 h, last). And add the row that is missing altogether: **the card UI in the web app** (Lily and Matteo, 1.5 h), ahead of row 5. | The cards reach the user over REST and SSE. The two tools are for the chat and can come after the demo. As one row "see v2 plan" it hides that the UI has no owner. |
| **§8 row 9** ("drop → nudge → screen 'what's this' → draft", needs rows 4, 6, 7) | **Reorder and loosen it:** drop → card with the draft already on it → a second file changes the card → the photo and the reply letter. The script should need only row 4 and 8c. The bubble's "What's this?" is an optional 15-second beat. | As written, the draft comes last and sits behind the whole floating assistant (rows 2, 3, 6, 7, about 8 hours of work with 2.5 hours left). The draft is the v2 promise, so it should be the centre and work in the web app alone. |
| **§8 row 9** | One hour covers the script. Loading the second brain, checking the nine answers, rehearsing and recording do not fit in it. Gökhan should start now on the mock, not wait for rows 4, 6 and 7. | |
| **§8 row 7 and §6** | The example answer "You have a reminder for this: 63,08 € by 15.12, not paid yet" depends on the paid check and the cards, so row 7 also needs 8b and 8c. And with Wi-Fi off there is no live website to look at: use the reminder open in Preview. | |
| **§8 row 2** (`/screen/context`) | For today, the assistant can get the same result from two routes that exist: `POST /ocr` with the screenshot, then `GET /search` with the numbers and names. That takes row 2 (1.5 h) off Saif's critical path. When it is built: reuse the linker's id matcher for `hints`, and return `cards: DraftCard[]` for the matched files. | Saif's rows 1 to 3 add up to 4.5 hours before v2 starts. |
| **§4, `manage_draft {action, …}`** | Actions: `list`, `show`, `create` (a skill for a file), `revise` (an instruction). **Not** `approve`, `send` or `discard`. | Rule 3 of the same document: the model proposes, buttons act. |
| **§4, request flags `client` and `screen`** | They may change only the end of the prompt. The tool list and the static rules must be identical for the web app and the bubble. Pass at most 1,200 characters of screen text and the top three matches with their ids, so the model can call `read_files` at once. | Prompt cache (section 4.3). 2,000 characters and five matches cost about 1.5 s of prefill on every bubble question. |
| **§4, `get_case_memory`** | Keep it thin: it returns the case sheet (summary, timeline, open cards). Case context should already come inside `read_files`. | Fewer steps; the 4B answers more questions in two steps. |
| **§5b, the local-only guard** | Besides refusing forwarded requests, resolve each path first (symbolic links included) and then test it against the allowed roots; and check what address the API listens on. | A header test alone doesn't cover a link that points out of an allowed folder. |
| **§2 and §6, Tesseract** | Screen OCR with English-only data will misread German screens. Numbers still match, names with umlauts won't. | Install German data. |
| **§2, the "Understand" row** | Add after it: "Check: rules, 10 ms" and "Link, route, draft: section 2 of the v2 plan", and a `draft` event after `ready`. | |

---

## 9. Decisions I need from Saif

1. Apply the agy flags now (one minute down, tunnel included), or after the demo?
2. Rules pass first, before any card work: agreed?
3. The `DraftCard` contract and the named SSE event in section 2.4: agreed as the thing the frontend mocks today?
4. Install German Tesseract data?
5. Demo IBANs: checksum-valid at a bank code that cannot exist, or keep `DE00` and show the blocked check?

## 10. What I could not verify

- The linking and the cards are designed from the code and the test texts. None of it has run. The church-tax diagnosis in 3.1 follows from the code path; I did not reproduce the failing answer, because the expat set is not on `:8765`.
- The draft latencies are computed from measured token speeds, not measured as drafts.
- NPU numbers are FastFlowLM's, on AMD hardware we don't have.
- Marker's licence and the version numbering of Lemonade are unclear from what I found today.
- Whether `fts5vocab` is in the API virtualenv's SQLite, and whether llama-server lets us pin a request to a slot.
