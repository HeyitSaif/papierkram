# Summarise, find, organise: tested examples

What Papierkram can do with your files today. Every example below was run on 11 Dec 2026, 15:19–15:35, against a real
backend; the answers are the real ones, trimmed. Use it to:
- write the pitch and slides;
- build the UI;
- check that a change didn't break anything.
Personas and their stories: `USE_CASES.md`.

**Test data only.**
- `demo-data/` (household, 10 files);
- `demo-data-plus/` (Erika's bills, Max Mustermann's patient file, the Schneider ./. Baufix case; 21 files);
- `demo-data-expat/` (Priya, an expat in Berlin; 16 files).

Every name, number and IBAN is invented.

## How it was tested (repeat it the same way)

One scratch API, with its own empty brain, per demo set, so people never mix:

```bash
cd papierkram-api
PAPIERKRAM_BRAIN=/tmp/pk/expat/brain uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8769 &
PAPIERKRAM_BRAIN=/tmp/pk/plus/brain  uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8770 &
PAPIERKRAM_BRAIN=/tmp/pk/demo/brain  uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8771 &
R=$(cd .. && pwd)
curl -s :8769/ingest/path -H 'content-type: application/json' -d "{\"paths\":[\"$R/demo-data-expat\"],\"recursive\":true}"
curl -s :8770/ingest/path -H 'content-type: application/json' -d "{\"paths\":[\"$R/demo-data-plus\"]}"
curl -s :8771/watch       -H 'content-type: application/json' -d "{\"path\":\"$R/demo-data\",\"recursive\":true,\"existing\":true}"
```

Chat-route examples ran on a web copy pointed at the expat brain:
`BRAIN_URL=http://127.0.0.1:8769 npx next start -H 127.0.0.1 -p 3002` in `papierkram-web/`.

The models were the live ones, with the 11 Dec 15:00 flags:
- Qwen3.5-4B for chat and vision;
- Qwen3.5-2B for extraction;
- EmbeddingGemma 2;
- Moonshine.

File ids differ per brain. Look one up by its original name:

```bash
API=http://127.0.0.1:8769
id() { curl -s "$API/items?limit=200" | jq -r --arg n "$1" '.items[] | select(.name|contains($n)) | .id'; }
```

**Reading all 47 files took 7.5 minutes** with all three brains at once. They shared the model servers' two slots, so the
extraction step waited in a queue (35–50 s per file in this bulk run).
- **One file on an idle stack:** 3.0–7.4 s for the 20 fields (measured at 15:00).
- **A first card earlier:** the file is searchable by its words in 0.1–1.4 s (`upload_total`), before the model has read it.

Legend:
- ✅ works and is safe to claim;
- ⚠️ works with a caveat;
- ❌ wrong today (listed under [Gaps](#gaps-found-while-testing)).

---

## 1. Summarise

### 1a. One letter, explained in plain English ✅

**User:**
- web app: open the Rundfunkbeitrag reminder, then "Explain this file" in the Ask-this-file bar;
- bird: drop the PDF on it, then ask.

```bash
curl -s $API/ask -H 'content-type: application/json' -d "{\"question\":\"Explain this letter in plain English: who sent it, what do they want, by when, what happens if I ignore it?\",\"ids\":[\"$(id zahlungserinnerung)\"]}"
```

**Answer (4.1 s, 77 tok/s):**
> - **Who sent it:** Beitragsservice.
> - **What they want:** payment of **63.08 EUR** (55.08 base + 8.00 late fee).
> - **By when:** **15.12.2026**.
> - **If you ignore it:** a formal notice (*Festsetzungsbescheid*), then enforcement (*Zwangsvollstreckung*).
> - **Pay to:** IBAN DE72 0909 0027 0049 2718 30, reference **492718305**.

**Claim:** every fact is in the letter and correct.

### 1b. A voice memo as a to-do list ✅

Priya's English memo `2026-12-10_voice_memo_todo_before_christmas.m4a` (`ids: [$(id todo_before_christmas)]`), "Summarise this voice memo as a to-do list with dates."

**Answer (2.7 s):**
> - **2026-12-16 (morning):** plumber's appointment (confirmed).
> - **2026-12-18:** health insurance request (deadline).
> - Pay the overdue radio fee.
> - Biometric photo (Blue Card appointment in January).
> - Find out how to stop church tax.

**Caveat:** speech recognition writes "team offsite" as "team of sight" and adds a stray "trick photo". The items are right.

### 1c. A 3-page scan (image-only PDF) ⚠️

`2026-12-04_akte_baufix_scan_3_seiten.pdf`. OCR reads all 3 pages, and the 4B also looks at page 1.

**Question:** "Summarise this 3-page expert report: who wrote it, what damage, what cost, who is the witness, which case?"

**Answer (3.0 s):**
> - **Author:** Dipl.-Ing. K. Lorenz.
> - **Damage:** moisture at the chimney, faulty sealing, damaged Unterspannbahn.
> - **Cost:** 6.900,00 EUR brutto.
> - **Witness:** Frau Petra Albers (neighbour).
> - **Case:** 120.345/26.

**Claim:** reads facts from page 3 of an image-only scan; author, damage, cost and witness are right.

**Not yet:** the case number. OCR turned "12 O 345/26" into "120. 345/26". The links between files fold O/0 and still connect the report to the case (§3d); the summary does not.

### 1d. One case across many files ⚠️

**User:**
- web app chat: "Everything about Baufix";
- bird: the same question.

```bash
curl -s $API/ask -H 'content-type: application/json' -d '{"question":"Everything about Baufix: summarise the case across all files."}'   # plus brain
```

**Answer (7.5 s, from 3 files: the expert report, the client recording, the opposing lawyer's letter):**
> - **Client:** Mr Schneider (Dr. Hartmann's firm).
> - **Opponent:** Baufix GmbH.
> - **What happened:** water through the chimney on 02.10.2026; neighbour Petra Albers saw it.
> - **Repairs:** 6,900 EUR (expert).
> - **Baufix demands:** 8,400 EUR by 15.12.
> - **Deadlines:** 2026-12-14 photos of the damage; 2026-12-23 answer to the court.

**Claim:** pulls one case together from a scan, a recording and a letter in under 8 s.

**Caveats:**
- It mixes up one line: it says *Baufix* won't pay until the roof is fixed. It is Mr Schneider who says that.
- **Adding "with dates and deadlines" to the question breaks it** (gap 1).

**Second case,** "What's going on with my health insurance?" on the expat brain (4.7 s). The answer comes from the insurer's letter, the membership letter and her voice memo:
> Krankenkasse Spree wants a **current payslip** and a **passport photo** for the health card by **18.12.2026**, by post or app; Versichertennummer N184402917. ✅

### 1e. "What does this want from me?" about the screen ✅

**User:** with a browser showing the Beitragsservice account page, press the eye button in the bird's ask pill. Then ask.

**Step 1: the screen is matched to the files** (no LLM, **0.7 s**).

```bash
curl -s $API/screen/context -F image=@demo-data-expat/2026-10-05_rundfunkbeitrag_anmeldung.png -F app=Safari -F "title=Rundfunkbeitrag – Mein Konto"
```

The hints it returns:
> - Reference "492 718 305" is on screen and in 2 files: *Rundfunkbeitrag: Anmeldung Ihrer Wohnung*, *Rundfunkbeitrag Payment Reminder*.
> - Sender "Beitragsservice" is on screen and in 2 files.
> - …

Matches: Anmeldung, Payment Reminder, Confirmation of Registration, Account Statement November, Wohnungsgeberbestätigung.

**Step 2: the bird's chat** (`client: "bubble"`, `screen: {screen_id}`). The model called `read_files` on 3 files at 4.5 s; the first words came at 9.6 s, the whole answer at 14.2 s.

```json
POST :3000/api/chat {"messages":[…"What does this want from me?"], "client":"bubble", "screen":{"screen_id":"s_b26cc621"}}
```

> - The Beitragsservice wants payment for Sep–Nov 2026: 55.08 € per quarter.
> - The 15.10 payment was not received (Spreebank statement, November).
> - The 10.11 reminder adds an **8.00 €** Säumniszuschlag.
> - **Transfer 63.08 € to DE72 0909 0027 0049 2718 30, reference 492718305, before 15.12.2026.**

**Claim:** it connects what is on the screen to three files and the bank statement, entirely on the laptop.

**Caveat:** in `bubble` mode the answer is longer than the 3 sentences the panel asks for.

### 1f. German letter → English summary ✅

The insurer's letter is a phone photo in German: `ids: [$(id anforderung_einkommen)]`. Question: "Summarise the letter from the Krankenkasse asking for documents, in English."

**Answer (2.3 s):**
> Krankenkasse Spree (02.12.2026) asks Frau Priya Nair for:
> - proof of current income (e.g. a payslip);
> - a passport photo for the health card.
>
> Send them by post or app by **2026-12-18**.

**Claim:**
- answers in the question's language;
- a photo of a German letter becomes an English summary in about 2 s once filed;
- reading the photo itself took 9.1 s (4B vision) plus 0.3 s OCR, at ingest.

### 1g. "What do I have to do before Christmas?" (web app chat) ✅

`get_deadlines` ran at 3.4 s; the answer was complete at 5.9 s (expat brain):
> - **Dec 15:** pay 63.08 EUR Rundfunkbeitrag.
> - **Dec 15:** hand over the keys to the building management.
> - **Dec 16:** heating repair and water-pipe inspection; plumber's appointment (voice memo).
> - **Dec 18:** income proof and passport photo to Krankenkasse Spree.

This matches the right answer in `DEMO_EXPAT.md`.

---

## 2. Find

**How search works:**
- one call: `GET /search?q=…`;
- no LLM involved: SQLite FTS5 (BM25 over the text and the 20 fields) + EmbeddingGemma vectors (text, image and audio in one space) + exact reference numbers.

**What a response carries:**
- **`mode`:** `single` opens the file, `many` shows a grid, `none` means nothing above the floors.
- **`reason`:** why that mode.
- **`why`:** which signals matched.
- **`hit`:** the line that matched, with a page or a second for audio.

**Where it's used:** the chat's `search_files` tool calls it, and so do the bird's ask pill and the dashboard search box.

**Speed:** every search below took **9–15 ms** inside the API (`took_ms`), and under 20 ms door to door.

| Query (brain) | Mode, reason | Top hits (score), matched line | |
|---|---|---|---|
| `lab values from November` (plus) | single: fused score 1.6× the second | **Laborbefund: Diabetes und Entzündung** (health), then the discharge letter | ✅ by meaning, English query → German lab report |
| `the letter about my flat key` (expat) | many | 1 landlord voice memo, 2 to-do memo, 3 Wohnungsgeberbestätigung, **4 Heating repair and water pipe inspection notice** (the letter that says "key by 15.12") | ⚠️ the right letter is 4th; `Schlüssel` puts it 1st (gap 6) |
| `492 718 305` (expat) | many: 2 files carry this reference id | **Payment Reminder** (1.03), **Anmeldung Ihrer Wohnung** (1.03); hit `«492» «718» «305»` | ✅ number with spaces, exact |
| `12 O 345/26` (plus) | many: 2 files carry this reference id | **Landgericht Verfügung**, **Team meeting: Kanzlei Hartmann** ("Klageerwiderung … bis 23.12.2026 fällig") | ⚠️ misses the expert report, whose OCR reads "120. 345/26" (gap 7) |
| `won't pay until the roof is fixed` (plus) | single: rank 1 in BM25 and dense | **Roof repair case with Mr. Schneider** (recording), hit at **9.57 s**: "I won't pay until the roof is fixed" | ✅ inside audio, jumps to the second |
| `team offsite` (expat) | many | **Voice memo: German letters before Christmas**, hit at **19.14 s** ("team of sight") | ✅ inside audio despite the transcription slip |
| `Petra Albers` (plus) | single: fused 1.6× | recording at **0.0 s** ("My neighbor, Petra Albers, saw the water"), then the expert report **page 3** | ✅ inside audio and on page 3 of a scan |
| `Heizung Meyer 386,75` (plus) | single: rank 1 in BM25 and dense | **Heating & Plumbing Meyer Invoice** (dark, tilted phone photo), then the handwritten note "Meyer 386,75 überweisen" | ✅ inside images, incl. handwriting |
| `late fee` (expat) | many | to-do voice memo, then **Rundfunkbeitrag Payment Reminder** (the letter says "Säumniszuschlag") | ✅ English word → German letter |
| `Baufix` (plus) | many | expert report (page 2), handwritten note "Frist Baufix 23.12.", opposing lawyer's letter | ✅ |

```bash
curl -s "$API/search?q=492%20718%20305" | jq '{mode, reason, took_ms, top: [.results[:3][] | {title, why, hit}]}'
```

### 2a. "What's this?" from the bird

**On the screen:** `POST /screen/context` (§1e) returns matching files in **0.7 s** without a model. Then the chat answers from those files. ✅

**On a photo before filing:** `POST /describe` (multipart `file`) reads an image with the 4B and files nothing.
- On the Meyer invoice photo it took **6.9 s** and returned the full text: "Heizung & Sanitär Meyer … Rechnung Nr. 2026-1207 … Summe netto 325,00 EUR …".
- Use it for "what is this?" on a photo you don't want to keep. ✅

```bash
curl -s $API/describe -F file=@demo-data-plus/2026-12-06_rechnung_heizung_meyer.jpg | jq -r .text
```

**User:**
- **Bird:** click it (or ⌥Space) and type. The eye button sends the screen; the answers stream from `:3000/api/chat` with `client: "bubble"`, and ⤢ opens `/dashboard?q=…`.
- **Web app:** type in the chat. `single` opens the file in the canvas (audio starts at the hit second); `many` shows a grid.
