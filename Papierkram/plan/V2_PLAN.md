# Papierkram v2: the proactive brain

**Drop a file → it is read, checked, linked to what you already have → a ready draft waits on your desk.**
Owner: Saif. Written 11 Dec 2026, 14:35, from two independent brainstorms on the same brief:
- Fable, effort xhigh, grounded in our code: [`notes/v2-brainstorm-2026-12-11/FABLE.md`](../../notes/v2-brainstorm-2026-12-11/FABLE.md)
- Gemini 4 Neon XHigh in Antigravity: [`GEMINI_NEON.md`](../../notes/v2-brainstorm-2026-12-11/GEMINI_NEON.md)

Brief: [`BRIEF.md`](../../notes/v2-brainstorm-2026-12-11/BRIEF.md).

Related plans:
- **[BRAIN_HUB.md](BRAIN_HUB.md)** is the client contract (routes, the 8 tools, drop zone, floating assistant). This plan builds on it and lists the changes it needs in §8.
- **[DEMO_EXPAT.md](DEMO_EXPAT.md)** is the demo story.

## 1. What both models agree on (so we stop debating it)

| Decision | Why |
|---|---|
| **A pipeline, not an agent.** Code decides dates, amounts, IBANs, "already paid" and which files belong together. The models only read pages and write sentences. | The 2B got 1 of 7 amounts and the court deadline wrong; regex rules got 7 of 7 (search bench). A card with a wrong date is worse than no card. |
| **No new frameworks.** No Mem0, Letta, Cognee, LangGraph, smolagents, Docling, Marker, Neo4j, Qdrant or Docker. We take ideas, not dependencies. | Each adds GBs or extra model calls per file. Our SQLite + extracted fields already hold the raw material. |
| **Memory lives in SQLite:** facts, links, cases, drafts. Plus a short case sheet per case, also written to a Markdown file. | Local, inspectable, zero extra RAM, and no model call per memory write. |
| **Skills are folders in the open Agent Skills format** (`SKILL.md` + German templates), discovered at start-up. | Gökhan can write a skill without touching code. AMD's GAIA reads the same format. |
| **Three-stage router:** rules, then embedding similarity, then the 2B with a JSON enum, only on a tie (~1 s, rare). | No big model to pick a skill. |
| **The chat model keeps 8 tools** (BRAIN_HUB): the 6 we have + `get_case_memory` + `manage_draft`. Skills are never tools. | A 4B gets worse at picking tools as the list grows. |
| **Most drafts need no model:** payment, calendar entry, checklist. Only letters use the 4B, at most ~80 words inside a template, then a number check. | Fast, and nothing invented. |
| **The model proposes, buttons act.** Approve, send, pay and delete are UI buttons calling REST. Nothing is sent by itself. | Trust, and law/health rules. |
| **No MCP inside the app.** An optional read-only MCP server later, so GAIA or Claude Desktop can query Papierkram. | Direct HTTP is 2 ms. |
| **Model split stays:** 2B background (extract, route, summaries), 4B on demand (chat, vision, letters). 9B only as an opt-in "pro" profile. | Also the AMD story: a small always-on model on the NPU, chat on the iGPU. |
| **Apply the agy server flags:** the stack drops from ~14 GB to ~4.5 GB, and the worst extraction from 21 s to 5 s (measured in `notes/agy-optimisation-2026-12-11/REPORT.md`). | Fits a 16 GB AMD laptop; faster cards. |
| **Keep the chat prompt's start byte-identical:** move the open file, date and voice flag out of the system prompt into the user turn, and pin chat to one llama-server slot and background drafts to the other. | Today every click busts the prompt cache, so 1–3 s are lost per turn. |

## 2. Where they differ, and what we do

| Topic | Fable | Gemini | **We do** |
|---|---|---|---|
| Demo story | One person: Priya, the expat (`demo-data-expat/`) | Three acts from `demo-data-plus/`: law firm → health → household | **Priya** (one story is stronger, and DEMO_EXPAT is built for it). The last 10 s: "the same engine keeps a law firm's deadlines" with the court card. |
| Memory shape | No entity table: people and orgs are already in `facets`, plus "who is the owner" in `meta`; **links carry a reason and the quoted passage** | `entities` table + ≤ 350-token case sheet + bi-temporal facts | **Fable's tables** (they plug into the existing code and close the church-tax gap) **+ Gemini's fixed token budget** for the case sheet. |
| Code in skills | Skill folders hold no code: `requires`, `slots` and `checks` name functions in `skillkit.py` | `check.py` inside each skill | **No code in folders.** Dropping in a folder must be safe. |
| Today's scope | Rules, links, 3 cards; the skill loader and new tools later | 5 skills, all tables, chat tools, AMD script in ~5 h | **Fable's slice** (§5). There are 2.5 h left. |
| Payment QR (GiroCode) | Later, unless a library is agreed in 10 min | Core wow moment | **Stretch:** only if pinned in the first 10 min. Demo IBANs must pass the checksum first (decision 5). |

## 3. The pipeline (one new call at the end of ingest)

```
drop / paste / phone photo / watched folder
  └─ ingest.process()  (v1: words, vision, 2B extraction, filing, vectors)            upload answers in 0.7 s
       ├─ 1 rules.apply()      right after extraction: relative deadlines ("2 Wochen ab Zustellung" → 23.12),
       │                        weekdays from the file's date, amounts, IBAN + payee, paid markers, appointments,
       │                        drop dates not written in the text                                         10 ms
       └─ proactive.after_ingest(id)
            2 memory.link()     facts from "Label: value" lines, same reference id → case, same fact
                                (Konfession: rk = Religion: rk), rare-word search → links with why + passage  50–150 ms
            3 skills.route()    rules → embeddings → 2B tie-break                                           ~0 s (+1 s rare)
            4 draft.build()     slots by code; the 4B writes prose only for letters                         0 s / 4–6 s
            5 checks            every number in a source, IBAN mod-97, sums, weekday, not already paid       10 ms
            6 drafts.revisit()  open cards this file touches: tick a checklist, "no payment in statement", clash
            7 case summary      2B, last, ≤ 120 words → brain/_cases/<case>.md                               2 s
  └─ SSE "draft" event → card in Today (web) and the floating assistant's badge
```

**Time from drop to card:**

| File | Today | With the agy flags |
|---|---|---|
| Text file | ~11 s | ~6 s |
| Phone photo | ~21 s | ~16 s |
| With a letter drafted | +4–6 s | +4–6 s |

No file takes more than 30 s. A chat answer with case context costs at most 1 s extra.

**Drafts worth making, in build order:**
1. pay invoice (fields + QR + .ics);
2. calendar entry with a "Vorfrist" (an early warning date) for court deadlines;
3. appointment checklist that ticks itself;
4. reply letter: send documents / ask for more time / short notice, German with English underneath;
5. payslip explanation;
6. folder for the tax advisor (ZIP);
7. law-firm deadline entry with the rule it was computed from.

**Not worth making:** anything that sends by itself, web-form filling, bank-API transfers.

## 4. Memory, tools and skills in one picture

- **Tables** (schema v2, details in FABLE.md §3.2):
  - `facts`: append-only, each with the character span that proves it, `superseded_by` for newer values;
  - `links (src, dst, kind, why, weight, passage)`;
  - `cases` and `case_files`;
  - `drafts`;
  - `deadlines` gains `kind` (deadline / payment / appointment), `time`, `basis` and `source` (model / rule).
- **The owner's profile** (tax ID, insurance number, religion, employer, IBAN) is a query over `facts`, not a table. It answers "what's my tax ID?" without a search.
- **What the model sees:** `read_files` returns each file + its linked passages + its case sheet, so the 4B *reads* the connection instead of having to find it.
- **Skills:** `papierkram-api/skills/<name>/SKILL.md`, with front matter `name`, `description`, and `metadata: requires / slots / checks / model / outputs / priority`, plus German templates with `{{slots}}`. They load in `api.lifespan` and reload with `POST /skills/reload`. A typo disables one skill with a clear line in `/system`.
- **Chat tools:**
  - `get_case_memory` returns the case sheet;
  - `manage_draft` does list / show / create / revise, and never approve / send / discard.

## 5. Today (14:35 → freeze 16:30, record and hand in by 17:15)

| Until | Saif (backend) | Lily (web app: drop zone + cards) | Matteo (floating assistant) | Gökhan |
|---|---|---|---|---|
| 14:45, everyone | Agree the `DraftCard` JSON + SSE `draft` event (FABLE §2.4); commit a mock `GET /drafts` with three expat cards. Decide the agy flags. | | | |
| 15:15 | **Rules pass** + tests on 6 demo texts | Drop zone (BRAIN_HUB row 4) + `DraftCard` payment variant from the mock | Bubble + panel, badge from `/drafts` | Test brain on :8766 with Priya #1–#8; fix the demo data issues (decision 5) |
| 15:50 | **Links** + linked passages in `/context` and `fmtFile()` | Today panel, checklist + letter variants, Approve/Dismiss | "What's this?" via `/screen/context` | Script + slides; re-run the 9 questions |
| 16:30 | **`drafts` table, `after_ingest`, 3 cards** (payment, checklist, send-documents letter), `/drafts` routes | Wire to live `/drafts` and `draft` events; copy + `.ics` hand-offs | Cards in the panel | Rehearse; fallback screenshots |
| 17:00 | Freeze. **Tunnel off, Wi-Fi off.** | | | Record the 2-min video, finish the PDF |

Matteo builds the floating assistant (his overlay is merged, 860202a), so the card UI in the web app is Lily's (BRAIN_HUB row 8e). If time is short, Lily builds the payment card first: it carries the demo's first beat.

**If Saif's column slips, cut in this order:**
1. model prose in letters (a full template is enough);
2. the 2B confirm in the checklist;
3. rare-word links (keep id and fact links);
4. the clash card.

**Not today:** the skill loader (write the three `SKILL.md` files anyway, so the format is visible), the router, case summaries, the two chat tools, QR, MCP, Lemonade.

## 6. The demo (3 min; [cut] = in the 2-min video)

1. **[cut]** A German letter pasted into a cloud chatbot ("your tax ID, your salary, and tomorrow it's forgotten"), then Wi-Fi off.
2. **[cut]** Drop the Rundfunkbeitrag reminder: card "Pay 63,08 € by Tue 15.12, linked to your registration (same Beitragsnummer)". Drop the bank statement: the card adds "no payment in November".
3. Drop the payslip: "114,44 € church tax because your registration says rk", with the line quoted. Drop the chat export: "Lukas: leave the church at the Amtsgericht". *Three files, three months apart: that's the memory.*
4. **[cut] The wow moment:** a phone photo of the insurer's letter → in ~20 s a finished German reply, English underneath, insurance number filled in, payslip attached, plus an amber line: *"Passport photo missing. You also need it for your Blue Card appointment on 12.01."* Approve → PDF.
5. Drop the voice memo → the plumber card flips: "You're at the offsite on 16.12; drop the key by 15.12."
6. **[cut]** "What do I have to do before Christmas?", answered by voice from the same cards. Then `/system`: everything on 127.0.0.1, ~4.5 GB. *"The same engine keeps a law firm's deadlines, where sending data out is not allowed."*

**AMD angle (say only what was tried):**
- the 2B/4B split is the NPU/iGPU split of an AI PC;
- three environment variables point the app at AMD's Lemonade Server, with no code change;
- skill folders use GAIA's format;
- ~4.5 GB fits a 16 GB Ryzen AI laptop.

**Ask the organisers now if a Ryzen AI laptop is free for 30 minutes.**

## 7. After the hackathon (full v2, about 3 working days)

About 29 h backend, 18 h web, 6 h floating assistant, 10 h data and pitch. Phases are in FABLE.md §7.2:
1. rules with answer sheets as tests;
2. schema v2 + linker + cases;
3. skill kit + loader + router;
4. seven skills with German templates;
5. drafts API + revisit + a morning run;
6. the two chat tools after an 80-check QA walk;
7. Today panel, case view, letter editor;
8. memory from chats, read-only MCP, Lemonade on AMD.

## 8. Changes this needs in BRAIN_HUB.md §8

- **Row 8 (v2)** doesn't need row 1 (`/ingest/path`, `/watch`). Split it into 8a rules → 8b links → 8c drafts + 3 cards → 8d the two chat tools (last). Add the missing row: **card UI in the web app (Lily + Matteo)**.
- **Row 9 (demo):** make the draft the centre and let it run in the web app alone (rows 4 + 8c). "What's this?" in the bubble is an optional 15-second beat. Gökhan starts now on the mock, without waiting.
- **`manage_draft`:** list / show / create / revise only.
- **Bubble requests:** screen text ≤ 1,200 characters, top 3 matches. The tool list stays identical for every client (prompt cache).

## 9. Decisions for Saif

1. **Agy flags:** apply now (a ~1-minute restart; the reserved ngrok domain keeps the same URL) or after the demo?
2. **Rules pass first**, before any card work?
3. **`DraftCard` JSON + SSE `draft` event** as the contract the frontend mocks today?
4. **German OCR data** (1.5 MB): install now? Both brainstorms say yes.
5. **Demo IBANs:** make them checksum-valid (at a bank code that can't exist) so the payment card and QR work, or keep `DE00` and show the "blocked" check?
