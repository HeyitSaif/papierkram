# Papierkram v2 — The Proactive Brain

**Architecture, Landscape & Build Plan (11 Dec 2026)**
*Grounded in the current v1 codebase ([ARCHITECTURE.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/ARCHITECTURE.md)), measured M4 Pro benchmarks ([REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md), [RESULTS.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/search-bench-2026-12-11/RESULTS.md), [RESULT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/lang-bench-2026-12-11/RESULT.md)), and the synthetic test corpus ([DEMO_PLUS.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/DEMO_PLUS.md)).*

---

## Executive Summary: One Opinionated Architecture

Papierkram v1 already proves the hardest part: four local models on one laptop, 2–46 ms hybrid search, live streaming voice, and zero cloud calls. Turning it into **v2 — a proactive desk that prepares ready-made drafts and remembers cases** — does **not** require a bigger model or a heavy agent framework. In fact, our own benchmarks prove the opposite:

1. **Deterministic spine, small-model drafting.** Never ask a 2B or 4B model to do German procedural deadline math, IBAN checksums, or cross-file duplicate detection. Rules in Python run in `< 10 ms` and already beat Qwen3.5-2B on amounts (`7/7` vs `1/7`) and dates (`11/12` vs `10/12`) in [RESULTS.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/search-bench-2026-12-11/RESULTS.md#L52-L77). Reserve Qwen3.5-4B for what only an LLM can do: reading noisy letters, writing formal German DIN 5008 replies, and conversing.
2. **Case-centric memory in SQLite, not a graph database.** Add four tables (`entities`, `cases`, `case_items`, `case_facts` + `drafts`) to [brain.sqlite](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/store.py#L14-L44). Every case compiles into a fixed-budget **≤ 350-token Case Sheet** mirrored to `data/brain/.cases/<slug>.case.md`.
3. **Auto-discovered `SKILL.md` folders.** Adopt the open `agentskills.io` folder convention (`SKILL.md` + optional `template.de.md` + optional `check.py`). FastAPI discovers them at boot, routes documents in three cheap stages (rules → EmbeddingGemma → 2B tie-breaker), and exposes only **two new meta-tools** (`get_case_memory`, `manage_draft`) to Qwen3.5-4B so its tool list stays at 8.
4. **Smarter *and* 67% leaner.** Applying the winning `llama-server` flags already measured in [REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md#L49-L70) cuts total AI stack RAM from **13.9 GB → ~4.5 GB** while cutting worst-case extraction time from **21.4 s → 5.3 s** — making v2 fit on a 16 GB AMD Ryzen AI laptop.

---

## 1. Landscape: What to Steal, What to Skip

**Recommendation:** **Add zero new agent, memory, or OCR frameworks.** Keep FastAPI + SQLite + numpy + `llama-server` + Next.js AI SDK. Adopt **one open file format** (`SKILL.md` from `agentskills.io`), **three lightweight patterns** (Letta's fixed-budget Core Case Sheet, Zep/Graphiti's bi-temporal fact supersession, and `pdfdetach` ZUGFeRD XML extraction), and **one AMD deployment profile** (Lemonade Server + thin GAIA/MCP shim).

### Evaluation Matrix

| Category | Project | Licence | Cost (RAM / Latency / Complexity) | Take What? | Opinionated Verdict |
|---|---|---|---|---|---|
| **Agent Memory** | **Mem0** | Apache-2.0 (core) | +0.5–1 GB (Qdrant/Chroma) + 1–2 extra LLM calls/turn | **Idea** | Skip library. Its extract-and-dedupe loop is too slow on 2B/4B; our ingest already extracts structured entities. |
| | **Letta** (MemGPT) | Apache-2.0 | Full agent runtime + Postgres/server; high control-loop latency | **Idea** | **Steal the Core Memory Block.** Keep a pinned ≤ 350-token Case Sheet per case; skip the Letta runtime. |
| | **Zep / Graphiti** | Apache-2.0 (Graphiti) | +1–2 GB RAM for Neo4j/FalkorDB + LLM triplet extraction | **Idea** | **Steal bi-temporal supersession** (`valid_from`, `valid_until`, `superseded_by`) as columns in SQLite `case_facts`. Skip Neo4j. |
| | **Cognee** | Apache-2.0 | Heavy Python dep tree; multi-pass LLM graph extraction (~40 s/doc on 2B) | **Nothing** | Duplicates our 20 verticals + `facets` table at 8× the latency. |
| | **MemOS** (MemTensor) | Apache-2.0 | OS-level multi-cube memory infra; over-engineered for 1 laptop | **Nothing** | Built for multi-node agent clusters, not a single-user local brain. |
| **Runtimes & Skills** | **Agent Skills (`agentskills.io`)** | Open spec | 0 MB RAM, ~40 lines of YAML/Markdown parser | **Spec / Format** | **Adopt directly.** `skills/<name>/SKILL.md` + `template.de.md` + `check.py` with 3-tier progressive disclosure is built for small models. |
| | **MCP** | MIT | Extra JSON-RPC process + schema token bloat if used internally | **Edge adapter only** | Keep Next.js ↔ FastAPI direct HTTP (`2 ms`). Optionally expose a 60-line `mcp_server.py` so AMD GAIA / Claude Desktop can call Papierkram. |
| | **PydanticAI** | MIT | Moderate dep; duplicates FastAPI Pydantic + Next.js AI SDK Zod | **Idea** | We already validate tool inputs and return targeted repair hints in [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L290-L313). |
| | **smolagents** | Apache-2.0 | Code-as-action `exec()` over private tax/health/legal files | **Nothing** | Unacceptable security surface for § 203 StGB files; audited `check.py` scripts inside skills are safer and deterministic. |
| | **LangGraph** | MIT | Heavy dependency graph for a 4-state pipeline | **Nothing** | A SQLite `status` column (`pending → approved → done/dismissed`) beats a graph framework on simplicity and debuggability. |
| **Document Parsing** | **Tesseract `deu+eng` + `pdfdetach` (ZUGFeRD) + 4B Vision** | Apache-2.0 / GPL (`poppler` CLI) | +15 MB disk (`deu.traineddata`), 0 MB resident RAM, `< 20 ms` ZUGFeRD | **Code (already installed)** | **Use this.** `poppler` (`pdfdetach`) reads embedded ZUGFeRD/XRechnung XML from German e-invoices ([downloaded-einvoices](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/DEMO_PLUS.md#L9)) with 100% accuracy; `media.py` already auto-uses `deu` once installed. |
| | **Docling** (IBM) | MIT | ~4–8 GB RAM, PyTorch + layout models, slow on CPU | **Nothing (for v2)** | Doubles stack RAM. Revisit post-hackathon only for multi-column clinical lab PDFs if `pdftotext` breaks. |
| | **Marker** | GPL-3.0 | ~4 GB RAM (PyTorch/Surya) + **copyleft licence** | **Nothing** | GPL-3.0 blocks commercial distribution to Kanzleien/practices. |
| | **MinerU** | Custom / mod. Apache-2.0 | ~8–16 GB RAM, heavy layout/VLM stack, licensing friction | **Nothing** | Overkill for 1–5 page German letters, invoices, and faxes. |
| | **olmOCR** | Apache-2.0 | 7B VLM (~6 GB RAM, 20–40 s/page on Apple Silicon) | **Nothing** | Duplicates Qwen3.5-4B vision at 3× the memory and latency. |
| | **PaddleOCR / RapidOCR** | Apache-2.0 | ~0.5–1 GB (Paddle) or ~40 MB (RapidOCR ONNX) | **Fallback only** | Keep Tesseract `deu+eng` + 4B vision now; evaluate `RapidOCR` (ONNX, 40 MB) post-hackathon for ultra-noisy faxes. |
| **Local Stacks** | **paperless-ngx / -gpt / -ai** | GPL-3.0 / MIT / MIT | Docker server stack; no audio, no multimodal embeddings, no drafts | **Ideas** | Already borrowed `.ics` calendar feed and doc-type prompt rules ([RESULTS.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/search-bench-2026-12-11/RESULTS.md#L82-L89)). Stay standalone on laptop. |
| | **Ollama / LM Studio** | MIT / Proprietary | Hides llama.cpp flags (`draft-mtp`, `-kvu`, `--cache-ram`, `--swa-full`) | **Nothing** | Using raw `llama-server` gave us our -81% RAM win ([REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md#L49)). |
| | **AnythingLLM / Open WebUI / Khoj** | MIT / Fair-Code / AGPL-3.0 | Generic RAG shells; non-OSI/AGPL licences on last two | **Nothing** | No deterministic canvas, no proactive drafts, no German domain engine. |
| **AMD Local-AI Stack** | **Lemonade Server** (`lemonade-sdk/lemonade`) | Apache-2.0 | OpenAI API on `:13305/v1`; routes to `flm` (NPU), `llamacpp` (Vulkan/ROCm), `whispercpp` | **Deployment target** | **First-class AMD backend.** Zero code rewrite: point `PAPIERKRAM_*_URL` + `CHAT_BASE_URL` at `:13305/v1` via `scripts/up-amd.sh`. |
| | **AMD GAIA** (`amd/gaia`) | MIT | Agent framework + CLI/UI wired to Lemonade + MCP | **Thin bridge** | Do not rewrite our backend into GAIA; expose Papierkram's tools via our thin `mcp_server.py` so GAIA can drive Papierkram on Ryzen AI. |
| | **ROCm / Vulkan `llama.cpp`** | MIT | Same GGUFs, same flags on AMD Radeon iGPU / Strix Halo | **Deployment target** | Direct drop-in portability from Apple Metal to AMD Radeon Windows/Linux. |

---

## 2. Proactive Pipeline: From File Drop to Ready-Made Draft

**Recommendation:** Make the pipeline **event-driven on every file drop**, backed by **one lightweight daily timer** (08:00 local, pure SQLite unless a state changes) for aging deadlines and missing-document alerts. Most importantly, **insert a deterministic German Fact & Deadline Engine *before* proactive triage** so v1's extraction errors never turn into wrong drafts.

### Step-by-Step Pipeline (Fixing Every v1 Weak Spot First)

```
DROP FILE ──► [1. Instant Index, < 1 s]
                • sha256 duplicate check (catches scan_rechnung_netzplus_kopie.pdf)
                • ZUGFeRD XML check via `pdfdetach` (< 20 ms → 100% exact IBAN/amount/date/sender)
                • pdftotext OR Tesseract `deu+eng` page 1 (~0.25 s) → searchable immediately
              ──► [2. Background Read + Hybrid Extraction, 3–8 s]
                • Photo/scan p.1 → 4B vision (:8080 slot 1); scan p.2+ → Tesseract `deu+eng`
                • Audio → Moonshine (:8091)
                • 20 verticals → 2B (:8081, parallel card+details)
                • Deterministic `facts_rules.py` + `fristen.py` (10 ms):
                    ✓ Fixes 2B `money` regression (7/7 amounts via German/EN currency regex)
                    ✓ Extracts full IBAN to private column, validates mod-97 checksum
                    ✓ Detects `paid` ("bereits bezahlt") & `autopay` ("SEPA-Lastschrift")
                    ✓ Fixes `12 0 345/26` → `12 O 345/26` (German court register regex)
                    ✓ Computes German statutory deadlines from *Zustellung* (§ 187/188/193 BGB, § 222 ZPO):
                      09.12.2026 + 2 weeks = 23.12.2026 (+ auto Vorfrist 16.12.2026), NOT 04.12 + 2w!
                    ✓ Resolves relative dates ("by Monday" from 10.12.2026 Thu → 14.12.2026)
                    ✓ Drops hallucinated today-date deadlines unless "heute"/"sofort" is in text
              ──► [3. Case Memory Link + Anomaly Scan, < 15 ms]
                • Resolve entities → attach to Case (e.g. `12 O 345/26` or `Max Mustermann`)
                • Cross-check Case Memory: duplicate bill? price mismatch vs note? requested doc already on disk?
              ──► [4. Triage → Skill Selection → Draft Generation]
                • Deterministic drafts (GiroCode QR, .ics Frist+Vorfrist): ready in < 20 ms → SSE `draft_ready`
                • LLM drafts (DIN 5008 reply/objection/dispute): queued on :8080 slot 1 (chat preempts!), ~3–4 s → SSE `draft_ready`
                • Deterministic post-check verifies every date/EUR/IBAN/Aktenzeichen in draft against source files!
              ──► [5. Dashboard "Waiting for Your Stamp" → Human Approve / Edit / Export]
```

### Triage Lanes

| Lane | Trigger Signal | What Runs | Dashboard Result |
|---|---|---|---|
| **`action_needed`** | Open payment (not paid, not autopay), court/Amt/insurer deadline, Mahnung, price discrepancy, missing docs requested | Matching Skill(s): deterministic `check.py` + 4B draft if letter needed | Appears at top of **Waiting for Your Stamp** queue with red/amber badge & check pills |
| **`calendar_only`** | Court hearing, doctor follow-up, train ticket, contract cancellation window, SEPA-Lastschrift with Sonderkündigung | Deterministic `calendar-event-ics` skill (0 LLM calls) | Compact calendar card with 1-click `.ics` + auto-included in `/deadlines.ics` |
| **`case_update`** | Dictation, lab results, expert report, meeting notes | Case Memory link + task extraction + rolling Case Sheet update on 2B | Updates Case Dossier; adds any concrete tasks to Checklist |
| **`archive_only`** | Paid receipt (`Buchhandlung 77812`), restaurant menu, reference doc with no action | Filed quietly, **no draft generated** | Quiet toast: `"Filed to bills/2026-11 · Already paid"` — zero inbox noise |

### Which Drafts Are Worth Building (and Which to Reject)

| # | Draft Type | Engine | Concrete Example from `demo-data-plus/` / `demo-data/` | Approval / Output Action |
|---|---|---|---|---|
| 1 | **Formal Reply / Objection Letter (`letter_draft`)** | 4B + `template.de.md` + post-verifier | **a)** Reply to Muster BKK (`KG-2026-77310`) attaching `Entlassbrief` found in Case Memory and flagging missing AU.<br>**b)** Finanzamt Fristverlängerung (`St.-Nr. 34/123/45678`) to 28.02.2027.<br>**c)** NetzPlus billing dispute (`44,99 €` vs `39,99 €` from `haushalt_todo.md`).<br>**d)** Kanzlei reply / Verteidigungsanzeige in `12 O 345/26` citing Lorenz's `6.900 €` report & witness Petra Albers. | Edit inline · Revise via chat/voice · **Print / Save DIN 5008 PDF** · **Open `.eml` / `mailto:`** · Copy |
| 2 | **SEPA Payment + GiroCode QR (`payment_draft`)** | **100% deterministic** (0 LLM tokens!) | `Heizung Meyer` (`386,75 €`, due `20.12.2026`), `Stadtwerke 2. Mahnung` (`133,40 €` incl. `5 €` fee, due `16.12.2026`), `Lena Park` (`1.250 €`, due `23.12.2026`). **Suppressed** for `Buchhandlung` (already paid) & `Kfz` (SEPA-Lastschrift). | **Scan EPC069-12 GiroCode QR with phone banking app** (offline!) · Copy IBAN/Ref · **Mark Paid** (ticks deadline done) |
| 3 | **Calendar & Fristenkontrolle (`calendar_draft`)** | **100% deterministic** (0 LLM tokens!) | `Landgericht 12 O 345/26`: Statutory Frist `23.12.2026` + **Vorfrist `16.12.2026`** + Hearing `03.02.2027 10:00 Saal 214`. `IT-Vertrag ByteHelfer`: Cancel-by `28.02.2027` + 30-day alert `29.01.2027`. | **Approve into `/deadlines.ics`** · Download `.ics` |
| 4 | **Action & Missing-Item Tasks (`task_draft`)** | Deterministic + 2B | `Teamrunde Kanzlei` (M. Becker: Mängelliste `18.12.`; T. Yilmaz: Vorfrist `27.01.`), `Sticky note` (call Mum `19.12.`, pick up Ramipril), missing `AU-Folgebescheinigung`. | Check off · Snooze · Assign |
| 5 | **Advisor / Insurer Hand-off Pack (`handoff_draft`)** | Existing `GET /export` ZIP + 4B 1-page cover brief | **Muster BKK packet:** Cover letter + `2026-11-20_entlassbrief_klinikum_fax.png`. **Steuerberater packet:** Finanzamt letter + `Heizung Meyer` Handwerkerrechnung (`386,75 €`). **Referendar brief:** `12 O 345/26` court order + Roth letter + 3-page Lorenz report. | **Download ZIP bundle** (originals + cover brief + `index.json`) |
| 6 | **Case / Patient Chronology Entry (`chronology_draft`)** | Deterministic + 2B | Auto-appends dated event to `Max Mustermann` timeline (pneumonia → Ramipril 5 mg → CRP 12 → cardiology referral) or `Schneider ./. Baufix` *Sachverhalt*. | View in Case Dossier · Export Markdown/PDF |

**Explicitly NOT built:** Automatic email sending, FinTS/HBCI banking execution, beA court submission, or medical diagnosis/treatment suggestions. Human-in-the-loop local export keeps Papierkram strictly outside MDR Rule 11 (medical device software), outside EU AI Act high-risk categories, and compliant with German lawyers' personal review duty under BRAK guidance (§ 43a BRAO).

### Dashboard UX & Approval Loop

- **Home View becomes the "Schreibtisch" (Proactive Desk)** using the existing paper-and-ink tokens ([DESIGN.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/DESIGN.md#L11-L23)):
  - **Top strip:** Three crisp mono counters (`Overdue / Urgent`, `Drafts Ready`, `Active Cases`).
  - **"Waiting for Your Stamp" queue:** Cards with red `ENTWURF BEREIT` / `FRIST` / `PRÜFEN` stamps, linked Case pill, skill badge, and verification pills (`✓ IBAN mod-97`, `✓ Entlassbrief attached`, `⚠ 5 € over note`, `⚠ AU missing`).
  - **Below the queue:** Existing binder spines (folders) and recent files.
- **Click any Draft Card → Split Review View:** Source document on top/left (with highlighted deadline/amount), editable draft on right (DIN 5008 preview or scannable GiroCode QR or `.ics` Frist+Vorfrist).
- **Four actions:** `Approve & Export` (logs a `user_action` fact into Case Memory + ticks deadline done if applicable), `Revise in Chat` (sends draft to left pane so you can type or speak *"Mach es höflicher und bitte um 14 Tage Aufschub"*), `Snooze`, or `Dismiss` (prevents re-drafting).

---

## 3. Memory: SQLite Case Dossiers ("Akten-Gedächtnis")

**Recommendation:** Model memory around **Cases (*Akten*) and Canonical Entities** inside the existing SQLite database ([store.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/store.py)) — **zero external graph or vector database**. Pair SQLite with a rolling, fixed-budget **≤ 350-token Case Sheet** mirrored to plain Markdown under `data/brain/.cases/`.

### Schema Additions to `brain.sqlite` (5 Small Tables)

```sql
-- 1. Canonical entities (people, orgs, reference IDs) with alias normalization
CREATE TABLE IF NOT EXISTS entities (
  entity_id TEXT PRIMARY KEY,          -- e_...
  kind TEXT NOT NULL,                  -- person | org | ref_id | place
  canonical TEXT NOT NULL,             -- "Klinikum Musterstadt", "12 O 345/26"
  norm TEXT NOT NULL,                  -- "klinikummusterstadt", "12o34526"
  aliases_json TEXT DEFAULT '[]',
  updated_at TEXT
);
CREATE INDEX IF NOT EXISTS entities_norm ON entities(kind, norm);

-- 2. Cases (living dossiers across files, voice memos, and chats)
CREATE TABLE IF NOT EXISTS cases (
  case_id TEXT PRIMARY KEY,            -- c_...
  slug TEXT UNIQUE,                    -- "12-o-345-26-schneider-baufix"
  title TEXT NOT NULL,                 -- "Schneider ./. Baufix GmbH (12 O 345/26)"
  domain TEXT NOT NULL,                -- household | legal | health | work
  primary_ref TEXT,                    -- "12 O 345/26"
  status TEXT DEFAULT 'open',          -- open | waiting | closed
  summary_md TEXT DEFAULT '',          -- <= 350-token rolling Case Sheet
  open_loops_json TEXT DEFAULT '[]',   -- missing docs, pending replies, unpaid bills
  updated_at TEXT
);

-- 3. Links between cases, files, and entities
CREATE TABLE IF NOT EXISTS case_items (
  case_id TEXT NOT NULL, item_id TEXT NOT NULL,
  role TEXT DEFAULT 'document',        -- primary | evidence | correspondence | voice | note
  link_reason TEXT,                    -- "ref:12o34526", "person:maxmustermann"
  linked_at TEXT,
  PRIMARY KEY (case_id, item_id)
);

-- 4. Bi-temporal facts & chat/user decisions (Graphiti pattern in 1 SQLite table)
CREATE TABLE IF NOT EXISTS case_facts (
  fact_id TEXT PRIMARY KEY,            -- cf_...
  case_id TEXT NOT NULL,
  fact_key TEXT NOT NULL,              -- deadline | amount | medication | decision | discrepancy | status
  value_json TEXT NOT NULL,
  source_type TEXT NOT NULL,           -- file | chat | user_action
  source_id TEXT,                      -- f_... or draft_id or chat_turn_id
  valid_from TEXT,                     -- ISO date when fact became true
  valid_until TEXT,                    -- NULL while active; set when superseded
  superseded_by TEXT,                  -- fact_id that replaced this fact
  created_at TEXT
);
CREATE INDEX IF NOT EXISTS case_facts_active ON case_facts(case_id, valid_until);

-- 5. Proactive drafts waiting on the dashboard
CREATE TABLE IF NOT EXISTS drafts (
  draft_id TEXT PRIMARY KEY,           -- d_...
  case_id TEXT,
  trigger_item_id TEXT NOT NULL,
  skill_name TEXT NOT NULL,
  draft_type TEXT NOT NULL,            -- letter | payment | calendar | task | handoff | chronology
  title TEXT NOT NULL,
  urgency TEXT DEFAULT 'medium',       -- overdue | high | medium | low
  due_date TEXT,
  status TEXT DEFAULT 'ready',         -- ready | approved | done | snoozed | dismissed
  payload_json TEXT NOT NULL,          -- typed payload (DIN 5008 fields, GiroCode data, .ics events, bundle ids)
  checks_json TEXT DEFAULT '[]',       -- deterministic verification badges (✓ IBAN, ⚠ missing doc, ⚠ verify date)
  source_ids_json TEXT DEFAULT '[]',   -- every file_id cited
  snoozed_until TEXT,
  created_at TEXT, updated_at TEXT
);
CREATE INDEX IF NOT EXISTS drafts_queue ON drafts(status, due_date);
```

### How Linking & Memory Roll-Up Work (Zero-LLM Clustering)

1. **Entity Resolution (< 2 ms):** Normalize via `norm_id()` (plus German court `0 → O` repair). Exact match on `entities.norm` first; if no match for `person`/`org`, check cosine similarity `≥ 0.86` via EmbeddingGemma against existing entities of the same `kind` (merges `"Dr. Krüger"` with `"Hausarztpraxis Dr. med. S. Krüger"`).
2. **Case Auto-Clustering (< 3 ms, priority order):**
   - **Exact reference ID match** (`12 O 345/26`, `KG-2026-77310`, `34/123/45678`) → instant attach.
   - **Patient / opposing-party match** (non-owner person + domain, e.g., `Max Mustermann` across fax, lab PDF, referral, BKK letter, dictation; or `Schneider` + `Baufix` across court order, opposing letter, 3-page scan, English intake audio, team notes) → instant attach.
   - **Org + 180-day window** (`NetzPlus GmbH`, `Finanzamt Berlin-Mitte`) → attach to vendor/authority case.
   - Standalone ephemera (`bahnticket`, restaurant menus) stay `case_id = NULL` so Cases never become noisy.
3. **Bi-Temporal Fact Updates:**
   - Newer file or user action writes into `case_facts`. When `sprachnotiz_finanzamt.m4a` adds `Fristverlängerung bis 28.02.2027`, it appends an active `deadline_extension` fact linked to `2027-01-15`. When the user marks `Heizung Meyer` paid, the `payment_due` fact sets `valid_until = 2026-12-11` and records `source_type = 'user_action'`.
   - When the user says in chat *"Hold payment to Baufix until the roof is repaired"*, the `get_case_memory` tool saves `fact_key = 'decision'` directly into `case_facts` — surviving browser reloads!
4. **The Rolling Case Sheet (`cases.summary_md`, ≤ 350 tokens):**
   - Built deterministically for **Header + Active Facts + Open Loops + Drafts** (zero hallucination risk), with a single 3-sentence **Situation Narrative** refreshed asynchronously by Qwen3.5-2B (~1.5 s on :8081) whenever a new file joins the case.
   - Also written to `data/brain/.cases/<slug>.case.md` so users can open and audit their own case memory in any text editor.

### Exact Token Budget per Step

Qwen3.5-4B degrades and slows down once prompts exceed ~5k tokens. Every step therefore enforces a strict token ceiling:

| Step | Model | Exact Prompt Contents | Total Input | Output Cap |
|---|---|---|---:|---:|
| **Extraction (20 verticals)** | 2B (:8081) | Static system prompt (585 tok) + document text head/tail (≤ 2,500 tok) + task (30 tok) | **1,200–3,100 tok** | 700 + 1,200 tok |
| **Case Narrative Rollup** | 2B (:8081) | Static rollup prompt (160 tok) + prior Case Sheet (≤ 350 tok) + new file verticals JSON (≤ 380 tok) | **~890 tok** | 180 tok |
| **Proactive Letter Draft** | 4B (:8080) | Static drafting prompt (200 tok) + user/firm sender profile (80 tok) + active `SKILL.md` + `template.de.md` (≤ 450 tok) + Case Sheet (≤ 350 tok) + triggering file verified facts & text (≤ 1,200 tok) | **~2,280 tok** | 450 tok |
| **Interactive Chat Turn** | 4B (:8080) | Static system prompt (520 tok) + **8 tool schemas** (750 tok) + recent 4 turns (≤ 600 tok) + active Case Sheet in user turn (≤ 350 tok) + tool output (≤ 1,800 tok) | **2,200–4,020 tok** | 300 (voice) / 900 tok |

---

## 4. Tools & Skills That Plug In Automatically

**Recommendation:** Build a **zero-dependency Skill Registry** (`papierkram-api/papierkram/skills.py`) that auto-discovers `SKILL.md` folders at FastAPI boot, routes files via a **3-tier cascade (Rules → EmbeddingGemma → 2B JSON)**, and exposes **only 2 new meta-tools** to Qwen3.5-4B (`get_case_memory` and `manage_draft`) so the chat model's tool surface never grows beyond 8 tools.

### Drop-in Skill Folder Format (`agentskills.io`-compatible)

FastAPI scans both built-in `papierkram-api/skills/*/` and user-added `data/brain/.skills/*/` at startup (plus `POST /skills/reload` for hot plug-in — zero code edits, zero restarts):

```text
skills/
├── court-deadline-fristenkontrolle/
│   ├── SKILL.md           # YAML frontmatter + Markdown drafting rules
│   ├── template.de.md     # DIN 5008 German court reply / Fristverlängerung template
│   └── check.py           # Deterministic ZPO § 222 / BGB § 193 Frist + Vorfrist + Aktenzeichen validator
├── krankenkasse-reply-bundle/
│   ├── SKILL.md
│   ├── template.de.md     # Cover letter quoting Ihr Zeichen (KG-...) + Anlagen list
│   └── check.py           # Queries Case Memory for requested docs (auto-attaches Entlassbrief, flags missing AU)
├── invoice-payment-girocode/
│   ├── SKILL.md           # mode: deterministic (0 LLM calls!)
│   └── check.py           # Paid/SEPA suppression, IBAN mod-97, note-discrepancy check, EPC069-12 QR SVG
├── finanzamt-extension-objection/
│   ├── SKILL.md
│   ├── template.de.md     # Fristverlängerungsantrag / Einspruch quoting Steuernummer
│   └── check.py           # Checks if voice memo already notes agreed extension
├── contract-cancellation-watch/
│   ├── SKILL.md
│   ├── template.de.md     # Kündigung / Sonderkündigung letter
│   └── check.py           # Computes cancel-by date + reminder offset
└── calendar-event-ics/
    ├── SKILL.md           # mode: deterministic (0 LLM calls!)
    └── check.py           # Builds VEVENT entries for hearings, follow-ups, travel
```

Example `SKILL.md` frontmatter (portable, readable by non-engineers like Gökhan):

```yaml
---
name: krankenkasse-reply-bundle
description: Draft a cover letter and document bundle when a German health insurer (Krankenkasse, BKK, AOK, TK, Barmer) asks for missing patient documents by a deadline.
domains: [health, household]
mode: hybrid                   # deterministic | llm_draft | hybrid (check.py + 4B fill)
draft_type: letter
priority: 90
triggers:
  categories: [health, letters]
  keywords_any: ["krankenkasse", "krankengeld", "fehlende unterlagen", "bkk", "aok", "barmer", "techniker"]
  require_fields: [deadlines]
output_checks: [verify_dates, verify_refs, check_attachments]
---
# Instructions
Write a concise German DIN 5008 cover letter to the insurer quoting `Ihr Zeichen`...
```

### 3-Stage Skill Router (No Big Model Required)

| Stage | Mechanism | Latency | Share of Files |
|---|---|---:|---:|
| **1. Declarative Rules** | Matches frontmatter `categories`, `require_fields`, `keywords_any` + regexes against extracted verticals and text. Multiple orthogonal skills may fire (e.g., court order triggers both `court-deadline-fristenkontrolle` and `calendar-event-ics`). | **< 1 ms** | ~85% |
| **2. EmbeddingGemma Similarity** | Dot product of the file's already-computed 768-d digest vector against the `(N, 768)` matrix of skill descriptions embedded once at FastAPI boot (`50 ms` total at startup). Candidates scoring `≥ 0.68` pass to Stage 3. | **~1 ms** (vector already cached) | ~12% |
| **3. 2B JSON Tie-Breaker** | Fires **only** when Stage 1 had 0 hits and Stage 2 found 1–3 candidates. Calls Qwen3.5-2B (:8081) with strict JSON enum `{"skill": "<cand1>|<cand2>|none", "reason": "..."}`. | **~0.8 s** | ~3% |

### Keeping the 4B Tool List Small (Hard Cap = 8 Tools)

Adding one chat tool per skill would blow up Qwen3.5-4B's prompt and wreck tool selection. Instead:

- **Keep v1's 6 tools** in [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L154-L316) (`search_files`, `read_files`, `open_file`, `browse_folder`, `get_deadlines`, `render_canvas`).
- **Add only 2 meta-tools:**
  1. `get_case_memory({ case_or_query, save_decision? })` — reads a Case Sheet + chronology + linked drafts, or records a user decision into `case_facts`.
  2. `manage_draft({ action: "list" | "create" | "revise", skill?, item_id?, draft_id?, instruction? })` — lists waiting drafts, invokes *any* backend skill on demand, or revises an existing draft.
- **Zero prompt bloat:** The 4B sees only a compact 1-line skill list inside `manage_draft`'s description (~100 tokens for 7 skills). The full `SKILL.md` and `template.de.md` are loaded **inside FastAPI** during draft generation, never stuffed into the chat window.
- **MCP Verdict:** **Do not use MCP internally.** Keep Next.js ↔ FastAPI direct HTTP (`2 ms`). Add one optional 60-line `papierkram-api/papierkram/mcp_server.py` (stdio/SSE) *only* as an external adapter so AMD GAIA, Claude Desktop, or Cursor can query Papierkram's memory and drafts.

---

## 5. Lean, Fast, Optimised: Real Budgets for This Laptop

**Recommendation:** Apply the exact `llama-server` tuning already verified on this M4 Pro in [REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md), stay on **4B chat + 2B extract** (do **not** promote 9B to default), enforce **slot affinity + static prefix pinning** on `:8080`, and precompute deterministic drafts inline while priority-queuing LLM drafts behind live chat.

### Immediate Memory & Speed Win (Measured in `REPORT.md`, Zero Downloads)

| Port | Process | v1 Live RAM ([REPORT.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/notes/agy-optimisation-2026-12-11/REPORT.md#L13-L19)) | v2 Tuned Flags | v2 RAM | Speed Gain |
|---:|---|---:|---|---:|---|
| **8080** | Qwen3.5-4B Chat + Vision + Drafting | **9,640 MB** *(7.5 GB unbounded prompt cache!)* | `-kvu --kv-unified-per-slot 12288 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --spec-draft-n-max 4 --cache-ram 1024 -ctxcp 8 --swa-full` | **1,860–2,438 MB** | **74–109 tok/s**, 80/80 checks, median `6.75 s` |
| **8081** | Qwen3.5-2B Extract + Routing + Rollup | **2,733 MB** *(637 MB unused `mmproj`!)* | **Drop `--mmproj`**, `-kvu 8192 -ctk q4_0 -ctv q4_0 -b 2048 -ub 512 --cache-ram 512 -ctxcp 4 --swa-full --spec-draft-n-max 3` + parallel 2-call | **808–849 MB** | Max file `21.4 s → 5.32 s` (**3.8× faster**), 103/110 quality |
| **8090** | EmbeddingGemma 2 | **917 MB** | `-c 2048 -b 2048 -ub 2048` (batches of 32–64) | **~720 MB** | ~5 ms/text, ~75 ms/image |
| **8091** | Moonshine DE+EN Streaming STT | **614 MB** | Keep loaded once | **614 MB** | 0.8 s live partials |
| **8765 / 3000** | FastAPI + SQLite + Next.js | **148 MB** | Add FTS5 `trigram` + 5 memory/draft tables + skills | **~170 MB** | Search `2–46 ms`, Case/Skill match `< 15 ms` |
| **Total** | **Whole Papierkram v2 Stack** | **14.05 GB** | | **~4.2–4.8 GB** | **-9.3 GB (-66% RAM!) — fits 16 GB laptops** |

### Model Assignment (2B vs 4B vs 9B)

| Job | Assigned Engine | Why |
|---|---|---|
| ZUGFeRD XML, Tesseract `deu+eng`, German amounts/IBAN/Aktenzeichen, ZPO Fristen math, Case linking, anomaly checks, GiroCode QR, `.ics` drafts, Stage 1 routing | **Pure Python + SQLite (CPU)** | 100% deterministic, `< 20 ms`, 0 GPU contention, eliminates all v1 date/amount/ID bugs. |
| Semantic search, Stage 2 skill routing, fuzzy entity merge | **EmbeddingGemma 2 (:8090)** | Already computed at ingest; dot product in numpy is `< 1 ms`. |
| 20-vertical extraction, Stage 3 skill tie-breaker, Case Sheet narrative rollup, meeting task extraction | **Qwen3.5-2B (:8081)** | 115–146 tok/s, 850 MB RAM, never touches `:8080`. |
| Interactive chat + 8 tools, photo/scan p.1 vision OCR, formal German DIN 5008 letter drafting & revisions | **Qwen3.5-4B (:8080)** | 74–109 tok/s; dramatically better German prose and instruction following than 2B. |
| **Qwen3.5-9B** (on disk) | **Opt-in `CHAT_PROFILE=pro` only** | At 33 tok/s & ~7 GB RAM it doubles latency and breaks the 16 GB laptop story. Do **not** make default. |

### Latency Budget: Background vs. On-Click

| Moment | Runs When | Steps | Budget |
|---|---|---|---:|
| **Drop file** | Synchronous (`POST /ingest`) | Save + sha256 + `pdfdetach`/pdftotext/Tesseract p.1 + FTS + instant embed | **0.3–1.0 s** (searchable at once) |
| **Card + Deterministic Drafts** | Background (high priority) | Vision p.1 if photo (5–7 s on :8080 slot 1) → 2B parallel verticals (3–5 s on :8081) → `facts_rules` + `fristen` + Case link + GiroCode / `.ics` / anomaly drafts (`< 25 ms`) | **4–5 s (PDF/audio)** · **9–12 s (photo)** |
| **Proactive Letter Draft + Rollup** | Background (low priority — yields to live chat!) | 4B DIN 5008 letter on :8080 slot 1 (300 tok @ ~85 tok/s = 3.5 s + 0.5 s prefill) + deterministic post-verifier (5 ms) + 2B Case rollup on :8081 (1.5 s in parallel) | **+4.0 s** (total ~8–16 s from drop to ready letter!) |
| **Approve / Export / Revise** | On click only | PDF/EML/ZIP export (`< 50 ms`); chat/voice draft revision (`3–4 s` on :8080 slot 0) | **Instant** / **3–4 s** |

### Two Crucial KV-Cache Fixes (Saves 1–3 s per Turn)

1. **Stop busting the KV prefix cache in [route.ts](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-web/app/api/chat/route.ts#L321-L341).** Today `SYSTEM(ctx)` interpolates `ctx.open`, `ctx.lang`, and `ctx.voice` directly into the system prompt — invalidating llama-server's prefix cache every time the user clicks a different file! Move `open` file, active `Case Sheet`, `today`, and `VOICE_NOTE` into the **user turn**, keeping the system prompt + 8 tool schemas 100% byte-identical across turns. (Qwen3.5 is a hybrid SSM/attention model where `--cache-reuse` is disabled under `--mmproj` — exact prefix match is the *only* cache hit path.)
2. **Slot affinity on `:8080` (`-np 2`).** Pin interactive chat to `id_slot: 0` and route vision OCR + background proactive drafting to `id_slot: 1` (with an `asyncio` gate so background drafting pauses while a chat turn is streaming). Live chat stays hot in KV RAM and never waits behind an incoming scan.

### What Must NOT Be Added

- **No** Neo4j, FalkorDB, Qdrant, LanceDB, Redis, or Docker containers.
- **No** LangGraph, Letta, Mem0, Cognee, or smolagents runtimes.
- **No** PyTorch OCR dependencies (Docling, Marker, MinerU, olmOCR).
- **No** LLM calls on the `GET /search` hot path (keep search at `2–46 ms`).
- **No** Qwen3.5-9B or Qwen4-35B-A3B in the default startup profile.
- **No** silent auto-sending of emails or bank transfers.

---

## 6. Winning the Hackathon: The 3-Minute Demo & AMD Angle

**Recommendation:** Stop pitching v1's "search my menus" toy story and lead with **v2's "Proactive Offline Desk" across one crisp 3-act arc from `demo-data-plus/`** — **Law Firm (live drop) → Healthcare (cross-file case memory) → Household (smart GiroCode + anomaly)** — all with **Wi-Fi off** and **4.5 GB live telemetry** on screen.

### The 3-Minute Demo Script (Every File Already Exists in `demo-data-plus/`)

| Time | On Screen | Action & The "Wow" Moment | Voice-Over Beat |
|---|---|---|---|
| **0:00–0:25** | TopBar (`● local · 4.5 GB RAM · 0 network`) + toggle macOS **Wi-Fi OFF** live | Open Papierkram v2 **Schreibtisch** (Proactive Desk). | *"German doctors lose 61 days a year to paperwork; 88% of German law firms have under 10 people. Under § 203 StGB and § 393 SGB V, they are legally forbidden to upload these files to cloud AI. Watch what happens with the Wi-Fi off."* |
| **0:25–1:20** | **WOW #1 — Law Firm (`Schneider ./. Baufix`, `12 O 345/26`)** | Brain already holds the opposing lawyer's 8,400 € demand, the 3-page scanned expert report (`6.900 €`, witness Petra Albers), and Mr Schneider's voice call. **Drop `2026-12-09_landgericht_verfuegung.png` live.** Within ~10 s: red `EINGEGANGEN` stamp → links automatically to Case `12 O 345/26` → computes real ZPO deadline **`23.12.2026`** (from *Zustellung*, NOT the 04.12 letter date!) + **`Vorfrist 16.12.2026`** + hearing `03.02.2027` → opens **ready-made DIN 5008 reply draft** citing Lorenz's 6,900 € report and Petra Albers, every number backed by a clickable source chip. | *"I didn't type a single prompt. Papierkram read the court order, fixed the OCR, linked it to three existing files including a voice recording, computed the exact § 276 ZPO deadline and Vorfrist, and placed the reply letter and calendar entries on my desk."* |
| **1:20–2:00** | **WOW #2 — Healthcare (`Max Mustermann`, `KG-2026-77310`)** | Click the ready draft triggered by `2026-12-08_brief_krankenkasse_unterlagen.png`. Show how the `krankenkasse-reply-bundle` skill **found Max Mustermann's faxed `Entlassbrief` from 20.11 in Case Memory, drafted the cover letter, bundled the attachment as a ready ZIP, and flagged `⚠ Missing: AU-Folgebescheinigung ab 21.11`**. Press mic (live Moonshine streaming): *"Ergänze, dass die Folgebescheinigung morgen folgt."* → draft updates live. | *"It keeps longitudinal memory per patient. When the insurer asked for two files by December 22, Papierkram found the faxed hospital discharge letter we already had, built the reply packet, and flagged the one document still missing."* |
| **2:00–2:30** | **WOW #3 — Household Bills (Zero-Hallucination Trust)** | Click the Bills strip on the dashboard: `Buchhandlung 77812` quietly archived (`Already paid`), `NetzPlus 44,99 €` flagged amber (`⚠ Your note says 39,99 € — dispute letter ready instead of payment`), and `Heizung Meyer 386,75 €` displaying a **scannable GiroCode QR right on screen** (hold up phone camera briefly to show instant SEPA recognition!). | *"It knows when NOT to pay: already-paid bills stay quiet, price discrepancies draft a dispute, and valid bills become an offline GiroCode you scan straight with your banking app."* |
| **2:30–3:00** | Architecture slide / TopBar `/system` telemetry + AMD mapping | Show `4.5 GB total RAM`, `2 ms` SQLite+numpy search, `skills/` folder (just Markdown + Python), and the **AMD Ryzen AI** split. | *"Four small open models, 4.5 gigabytes — cut by two-thirds from this morning — plug-in `SKILL.md` skills, zero cloud APIs. Built on OpenAI-compatible GGUF endpoints so it drops straight onto AMD Lemonade Server: background ingest and embeddings on the XDNA2 NPU, interactive drafting on Radeon iGPU, and skills bridged to AMD GAIA. Papierkram v2 doesn't wait to be asked."* |

### Why the AMD Angle Lands Honestly With Judges

- **Concrete, non-fakeable alignment:** Every model call already goes through configurable `127.0.0.1` OpenAI-compatible endpoints ([config.py](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/papierkram-api/papierkram/config.py#L17-L21)). Adding `scripts/up-amd.sh` (pointing to Lemonade on `http://127.0.0.1:13305/v1`) plus a 60-line `mcp_server.py` (GAIA bridge) is real, inspectable code in the repo.
- **Architectural story AMD cares about:** A proactive background agent is the *textbook* workload for **heterogeneous Ryzen AI silicon** — always-on document extraction (`2B` / `Gemma-4-E2B`), embeddings (`EmbeddingGemma-NPU2`), and STT (`whispercpp`) run continuously on the **low-power XDNA2 NPU (FLM)** without spinning up fans, while on-demand DIN 5008 drafting and vision OCR burst on the **Radeon iGPU (Vulkan/ROCm)** — all inside **4.5 GB** on a standard 16 GB Ryzen AI laptop.
- **Honesty rule (from [PITCH.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/PITCH.md#L74)):** Only claim *"running live on XDNA2 NPU"* if tested on a borrowed Ryzen AI machine at the venue; otherwise state *"verified on Apple Metal today, wired for AMD Lemonade + GAIA with zero app-code changes."*

---

## 7. Build Plan: Phases, Hours, Owners, Cut List & Risks

Designed around the exact team split in [TEAM.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/TEAM.md#L11-L16) (**Saif** = backend/models/chat route, **Lily & Matteo** = frontend/canvas/dashboard, **Gökhan** = test data, German `SKILL.md` templates, positioning & pitch). Note how separating skills into Markdown folders lets Gökhan author real German Kanzlei/Praxis/Household templates in parallel while Saif builds the engine and Lily/Matteo build the UI against frozen contracts.

### Phase Breakdown (~5 Clock Hours Across 4 People for v2 Hackathon MVP)

| Phase | Clock Time | Saif (Backend & Models) | Lily + Matteo (Frontend) | Gökhan (Data, Skills & Pitch) | Exit Gate |
|---|---:|---|---|---|---|
| **Phase 0: Stack Diet & Fact Trust** | **1.0 h** | Apply winning `REPORT.md` flags to `start_llm_chat.sh` & `start_llm_extract.sh`; install Tesseract `deu`; add `facts_rules.py` + `fristen.py` (23.12 ZPO fix, "by Monday", `money` 7/7, `12 O 345/26`, `paid`/`autopay`, `pdfdetach` ZUGFeRD); add FTS5 `trigram`; fix KV prefix in `route.ts` | Fix v1 papercuts (stuck "uploading", empty tool chips, PDF `#toolbar=0`, favicon); freeze TypeScript types for `Draft`, `Case`, `Skill` in `lib/brain.ts` | Verify all 21 `demo-data-plus/` files on new extractor; update `make_demo_plus.py` test IBANs to mod-97-valid dummy IBANs so GiroCodes scan cleanly on phones | Stack ≤ **4.8 GB RAM**; `12 O 345/26` deadline = `2026-12-23`, amounts = `7/7` |
| **Phase 1: Memory + Skills + Proactive Engine** | **2.0 h** | Add 5 SQLite tables in `store.py`; implement `memory.py` (entity resolution, case clustering, rolling Case Sheet) + `skills.py` (auto-discover `skills/*/SKILL.md`, 3-stage router, `check.py` runner, slot-1 priority-queued 4B drafter + post-verifier); wire ingest hook + SSE `draft_ready` + `/drafts`, `/cases`, `/skills` routes | **Lily:** Build Proactive Home Dashboard ("Schreibtisch": KPI strip + live SSE "Waiting for Your Stamp" draft queue + check pills).<br>**Matteo:** Build Split Draft Review View (DIN 5008 editable letter + GiroCode QR SVG + `.ics` Frist/Vorfrist preview + `Approve/Snooze/Dismiss`) | Author the 5 core skill folders (`court-deadline-fristenkontrolle`, `krankenkasse-reply-bundle`, `invoice-payment-girocode`, `finanzamt-extension-objection`, `calendar-event-ics`) with authentic German DIN 5008 `template.de.md` | Drop `landgericht_verfuegung.png` → auto-links Case `12 O 345/26` → `.ics` + DIN 5008 draft appear live on dashboard in `< 15 s` |
| **Phase 2: Chat Integration + AMD Adapter + Rehearsal** | **1.5 h** | Add 2 lean meta-tools (`get_case_memory`, `manage_draft`) to `route.ts` (total 8 tools); add `scripts/up-amd.sh` (Lemonade env profile) + TopBar RAM telemetry in `/system`; optional 60-line `mcp_server.py` (GAIA bridge) | Wire `Revise in Chat` button (text + voice streaming updates draft live), Case Dossier drawer (timeline + linked files + open loops), and TopBar live RAM/tok/s badge | Full 3-minute **Wi-Fi-off** run on `demo-data-plus/`; record 1080p backup video; export 6-page PDF with real v2 numbers (`4.5 GB`, `5 s`, `85 tok/s`) | 3-minute Wi-Fi-off demo passes end-to-end; `selfcheck.mjs` CLEAN; backup video ready |
| **Phase 3: Post-Hackathon Pilot (1–2 Weeks)** | *After event* | Daily `launchd`/Task Scheduler sweep for aging deadlines; SQLCipher encryption + immutable audit log; evaluate RapidOCR (ONNX) for extreme faxes; native Windows + Lemonade FLM NPU installer | Multi-case workspace filters; printable DIN 5008 PDF stylesheet; drag-to-merge cases | Pilot with 1 Berlin Kanzlei & 1 Hausarztpraxis; legal review of § 43e BRAO / § 393 SGB V slide wording; beA/DATEV/PVS export specs | Ready for real-world local pilot |

### Cut List (Drop in This Exact Order If Clock Runs Tight)

1. **`mcp_server.py` / GAIA bridge** (keep `scripts/up-amd.sh` Lemonade profile — 10 min vs 45 min).
2. **2B narrative Case Sheet rollup** (deterministic SQLite Case timeline + active facts + open loops already delivers 90% of the memory value with 0 LLM latency).
3. **Stage 3 2B skill tie-breaker** (Stage 1 rules + Stage 2 EmbeddingGemma covers 100% of `demo-data/` and `demo-data-plus/`).
4. **Live `Revise in Chat` draft patching** (keep inline text editing + copy/PDF/ZIP export in the Draft Review View).
5. **Never cut:** `REPORT.md` 4.5 GB RAM diet, deterministic `facts_rules.py` + `fristen.py` (fixes `23.12` and `money`), auto-discovered `SKILL.md` registry, Case linking (`12 O 345/26` & `Max Mustermann`), and the Proactive Desk showing ready DIN 5008 letters + scannable GiroCode QR + `.ics` Fristen.

### Top Risks & Mitigations

| Risk | Impact | Concrete Mitigation |
|---|---|---|
| **4B hallucinates a date, amount, or Aktenzeichen in a DIN 5008 draft** | Destroys lawyer/doctor trust on stage | Run a deterministic post-verifier on every LLM draft: extract all dates, EUR amounts, IBANs, and ref IDs from the draft and cross-check against `source_files` + `case_facts`. Flag any unverified token with a red `⚠ Verify` pill on the card. |
| **Background proactive drafting stalls live chat or voice on `:8080`** | Demo feels sluggish during Q&A | Pin chat to `id_slot: 0` and background vision/drafting to `id_slot: 1` with a chat-priority semaphore in FastAPI; keep GiroCode and `.ics` drafts 100% CPU-deterministic. |
| **Tesseract `deu` data missing offline at venue** | Multi-page German scans drop umlauts or `O` vs `0` | Install `deu.traineddata` before going offline, AND keep the deterministic German `Aktenzeichen` normalizer (`12 0 345/26 → 12 O 345/26`) as a second net. |
| **Contract drift between Saif (backend) and Lily/Matteo (frontend)** | Integration crunch right before freeze | Lock `/drafts`, `/cases`, `/skills`, and SSE `draft_ready` schemas in [ARCHITECTURE.md](file:///Users/mac/Documents/Work/hackathons/papierkram-local-hack/Papierkram/plan/ARCHITECTURE.md) in the first 15 minutes of Phase 0; frontend renders against realistic mock JSON until Phase 1 endpoints go live. |
| **Regulatory overclaim (MDR / EU AI Act / BRAO)** | Tough judge question from legal/health domain | Hard boundary in code and pitch: Papierkram *organises, tracks statutory deadlines, and prepares editable drafts for human sign-off*. It never diagnoses, never advises medically or legally, and never sends externally without user export. |
