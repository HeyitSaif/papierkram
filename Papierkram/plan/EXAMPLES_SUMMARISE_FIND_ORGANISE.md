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

---

## 3. Proactively find and organise

### 3a. Drop a folder, or watch one: what gets filed where ✅

**User:**
- web app: drop files on the drop zone;
- bird: drop files on it, or put them in `~/Papierkram Inbox`;
- laptop only: point at a folder.

The original is never moved; the brain keeps a copy.

```bash
curl -s $API/ingest/path -H 'content-type: application/json' -d "{\"paths\":[\"$R/demo-data-expat\"],\"recursive\":true}"
# -> {"accepted": [16 × {path, id, status}], "skipped": [], "missing": []}   (0.1 s; reading continues in the background, /events streams it)
curl -s $API/watch -H 'content-type: application/json' -d "{\"path\":\"$R/demo-data\",\"recursive\":true,\"existing\":true}"
# -> {"watch": {"id": "w_ea11f2", "ingested": 0, …}, "poll_s": 3.0}; 12 s later "ingested": 10
```

**What happens to each file:**
- it gets a title in plain words;
- it is renamed `YYYY-MM-DD_<title>.<ext>` and moved to `brain/<category>/<YYYY-MM>/`;
- a digest `.md` with the 20 facts sits next to it.

Real results from the expat brain:

| Dropped as | Filed as |
|---|---|
| `2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf` | `letters/2026-11/2026-11-10_rundfunkbeitrag-payment-reminder.pdf` |
| `2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg` | `health/2026-12/2026-12-02_krankenkasse-spree-request-for-income-proof.jpg` |
| `2026-09-22_brief_steuer_id_foto.jpg` | `tax/2026-09/2026-09-22_tax-id-notification-letter.jpg` |
| `2026-12-07_rechnung_umzug.pdf` | `receipts/2026-12/2026-12-07_invoice-for-moving-services.pdf` |
| `2026-10-28_voice_memo_call_with_landlord.m4a` | `home/2026-10/2026-10-28_voice-memo-call-with-the-landlord-about-heating.m4a` |
| `menu_baan_siam_thai.jpg` (demo brain, via `/watch`) | `food/2026-12/2026-12-11_baan-siam-thai-kitchen-menu.jpg` |

**Digest** (`GET /items/{id}/digest`) for the payslip, trimmed:

```
# Entgeltabrechnung November 2026
This document is a pay slip for Priya Nair, showing her gross salary of 6,000 EUR and net take-home pay of 3,346.48 EUR …
| Sender | Nordlicht Software GmbH |
| Money  | 3346.48 EUR (Auszahlungsbetrag 3.346,48 EUR) |
| Items  | Bruttogehalt 6000.0; Lohnsteuer -1271.58; Kirchensteuer -114.44; … Auszahlungsbetrag 3346.48 |
| Reference ids | 1047, 81 234 567 890, 65 140393, IBAN …4471 |
```

⚠️ **Categories are right for about two thirds of the files.** Wrong today (gap 5):
- the commercial lease went to `home`;
- the IT contract and the car insurance went to `work`;
- the unpaid Meyer invoice went to `receipts`;
- the expert report went to `other`;
- the bank statement went to `work`.

⚠️ **The digest masks the IBAN but not the Steuer-ID** (gap 4).

### 3b. Duplicates ✅

`scan_rechnung_netzplus_kopie.pdf` is a byte-identical copy of the NetzPlus bill. Dropping it files nothing new:

```json
{"accepted":[{"path":"brain/bills/2026-12/2026-12-03_invoice-for-internet-service.pdf","id":"f_23gu6","status":"ready",
  "title":"Invoice for Internet Service","duplicate":true}]}
```

The plus folder has 22 files and its brain holds 21.

**Not yet:** catching the same letter scanned twice (different bytes).

### 3c. Links between files, with the reason and the proof line ⚠️

After each file is read, `memory.py` links it to others:
- by the same reference number, fact, organisation, person or rare term;
- no model involved; the work takes milliseconds.

Real links, read from the `links` table:

| From | To | Why | Proof line |
|---|---|---|---|
| Rundfunkbeitrag Payment Reminder | Anmeldung Ihrer Wohnung (11.2) | same reference 492718305; same org Beitragsservice | `Beitragsnummer: 492 718 305` |
| Rundfunkbeitrag Payment Reminder | Spreebank statement November (3.2) | same org Beitragsservice | `Hinweis: Keine Lastschrift des Beitragsservice im November.` |
| Landgericht Verfügung | Team meeting Kanzlei Hartmann (9.95) | same reference 12 O 345/26; same org; same persons | `## Schneider ./. Baufix (12 O 345/26)` |
| Landgericht Verfügung | Expert report (7.47) | same reference 12 O 345/26 (OCR "120. 345/26", folded); same person Schneider | `Gerichtliches Aktenzeichen: 120. 345/26` |
| Landgericht Verfügung | Client recording (5.59) | same org Baufix ("Bufix" in speech, one typo allowed); same person Schneider | `Bufix wants 8,400 euros by the 15th of December.` |

**Claim:** "the reminder knows about the bank statement" is true, and that link is what makes the "not paid" check on the payment card (§3f) work.

**Not yet:** `GET /items/{id}` returns `related[]` with **`why: []` and no `passage`** (gap 2). The UI can't show the reason until that is fixed.

### 3d. Deadlines checked against the text (rules pass) ✅

The model proposes dates; `rules.py` recomputes the ones the text defines and keeps `source: "rule"` + `basis`:

| File | Model said | Rule made it | Basis (from the item's `verticals.deadlines`) |
|---|---|---|---|
| Landgericht Verfügung (photo) | 17.12.2026 | **23.12.2026** | "binnen einer Frist von zwei Wochen from Zugestellt am 09.12.2026" |
| Client recording, Schneider | 01.12.2026 | **14.12.2026** | "by Monday" counted from Thu 10.12.2026 |

```bash
curl -s $API/items/$(id landgericht) | jq '.verticals.deadlines'
```

### 3e. What's due: `/due-soon` ✅

```bash
curl -s "$API/due-soon?today=2026-12-11&days=14" | jq '.counts, [.groups[][] | {date, label, money, file: .item.title}]'
```

**Expat brain:** 5 in the next 7 days. They match the right answer in `DEMO_EXPAT.md`:
- 15.12 pay 63,08 € (Rundfunkbeitrag reminder);
- 15.12 hand over the keys;
- 16.12 plumber, from the letter and the voice memo;
- 18.12 income proof + photo to the Krankenkasse.

**Plus brain:** 1 overdue, 6 in the next 7 days, 6 later:
- **Overdue:** GP follow-up 27.11 (discharge letter).
- **Next 7 days:**
  - NetzPlus 44,99 € 14.12;
  - photos of damage 14.12;
  - Baufix 8.400 € 15.12;
  - Stadtwerke 133,40 € 16.12;
  - Mängelliste 18.12;
  - *train ticket 18.12* (noise: a travel date with its price, gap 8).
- **Later:**
  - Meyer 386,75 € 20.12;
  - Krankenkasse papers 22.12;
  - Lena Park 1.250 € 23.12;
  - court reply 23.12;
  - birthday call 19.12.

### 3f. Cards with the work done: `/drafts` ⚠️

```bash
curl -s -X POST "$API/drafts/rebuild?today=2026-12-11" | jq '.drafts[] | {title, status, checks}'
```

Expat brain: three cards.

| Card | Status | What's in it |
|---|---|---|
| **Pay 63,08 € to Beitragsservice**, due 15.12 | ready | Slots: payee, IBAN `DE72 0909 0027 0049 2718 30`, amount, reference `492718305`. Checks: IBAN mod-97 ✓, "8,00 + 55,08 = 63,08" ✓, "No payment to Beitragsservice in your statement *Spreebank Account Statement November 2026*" ✓, due in future ✓. Sources: reminder, registration, statement |
| **Appointment 12.01.2027: 4 of 7 documents ready** | ready | 09:30, Raum 214, Landesamt für Einwanderung, 100 € fee. Checklist: passport **bring**; biometric photo **missing** ("Krankenkasse Spree … asks for one too by 18.12."); contract, Wohnungsgeberbestätigung, Anmeldung, insurance **have** (each with its file); payslips **partial** "1 of 3 in your brain" |
| **Pay 55,08 € to Beitragsservice**, due 15.10 | ready ❌ | From the registration letter: no IBAN ✗, "overdue since 15.10.2026" ✗. Still `ready`, next to the 63,08 € card that replaces it: risk of paying twice (gap 3) |

**User:**
- the web app's card panel and the bird show `GET /drafts?status=open`, and new cards arrive live as `event: draft` on `/events`;
- Approve / Edit / Dismiss call REST;
- **nothing is paid or sent by itself.**

---

## 4. What's honest to claim

**Claim:**
- **Everything runs on the laptop:** 4 models, 3.4 GB in total; no cloud call.
- **Find by meaning, number, audio or images:** answers in **9–15 ms**. Audio results jump to the second; scans to the page.
- **Explain any file** in the user's language in 2–5 s once it's filed.
- **A case across files** (letter + scan + recording) in ~8 s.
- **Deadlines the text defines are recomputed by code,** not guessed: 23.12 and "by Monday" → 14.12.
- **"Not paid yet"** comes from the bank statement linked by organisation.
- **A Blue Card checklist** with what's there and what's missing.
- **Duplicate files are caught on upload.**

**Still being built:**
- link reasons in the UI (gap 2);
- stale payment cards (gap 3);
- category accuracy (gap 5);
- the O/0 OCR slip in case numbers (gap 7).

Fixed since: German dictations heard as English (gap 1b, fixed in fc74108).

---

## Gaps found while testing

Reported to the backend session with repros. Ranked by demo risk.

1. **`/ask` treats any question containing "deadline(s)"/"due" as a due-list question.**
   - **Repro:** `POST /ask {"question":"Everything about Baufix: summarise the case across all files, with dates and deadlines."}` on the plus brain.
   - **Result:** "I can't find any files or information about Baufix". The sources were the due list: discharge letter, internet invoice, train ticket…
   - **Without "with dates and deadlines":** correct (§1d).

   **1b. ✅ Fixed in fc74108. A German voice dictation came out as English nonsense, with a borrowed title.**
   - **Was:** `2026-12-10_diktat_hausarzt_mustermann.m4a` got `stt_lang: en`, the transcript "Let me introduce you to the best food trucks…", the title "Voice memo: call with the Finanzamt" (the title prompt's own example) and category `other`.
   - **Fix 1, `stt_server.py`:** the German model hears the first 5 s; the clip is German unless that text clearly reads English. The old rule wanted 8 % German stopwords, and a telegraphic dictation has almost none.
   - **Fix 2, `extract.py`:** the title rule describes the form instead of giving examples. A title carrying a prompt name the file doesn't contain, or a file with no text, gets its title from the file name.
   - **Now (re-ingested on a scratch brain):** `stt_lang: de`, "Diktat Praxis Dr. Krüger, 10. Dezember Patient Max Mustermann, Kontrolle nach Pleumonie, CRP rückläufig…", title **"Diktat: Patient Max Mustermann"**, filed under `health`. "CRP Kontrolle" and "blood pressure follow-up" find it first.
   - **Speed:** speech step 0.96 s for the dictation (was 4.5 s). The English clips got faster, 1.9–2.6 s (were 2.5–4.1 s), because the probe hears 5 s, not the whole clip.
2. **`GET /items/{id}` drops the link reason.**
   - `related[]` comes back with `why: []` and no `passage`.
   - The links table has both: `why = "same reference 492718305; same org Beitragsservice"`, `passage = "Beitragsnummer: 492 718 305"`.
   - **Cause:** `api.py` builds the related cards with `search.card()`, which doesn't carry `memory.linked()`'s fields.
3. **A stale payment card stays `ready`.**
   - "Pay 55,08 € to Beitragsservice" (from the registration letter, due 15.10) fails 2 checks: no IBAN, overdue.
   - It is superseded by the 63,08 € reminder (same Beitragsnummer), yet shows as ready.
   - **Should be:** `stale` or hidden.
4. **The digest shows the Steuer-ID in full** ("Reference ids: 1047, 81 234 567 890, …").
   - The IBAN is masked (…4471); `DEMO_EXPAT.md` promises masking of the Steuer-ID and the Versichertennummer too.
5. **Categories.**
   - Commercial lease → home; IT contract → work; car insurance bill → work; unpaid Meyer invoice → receipts; expert report → other; bank statement → work; Rundfunkbeitrag registration → tax.
   - **Fix:** a rule pass (contract words → contracts, "Rechnung … zahlbar bis" → bills) would fix most of them.
6. **"the letter about my flat key" ranks the right letter 4th.**
   - The letter says "Schlüssel"; the German word finds it first.
   - The English "key" → "Schlüssel" bridge is weak in the vectors.
7. **OCR "12 O 345/26" → "120. 345/26"** on the scanned expert report.
   - Links fold it, but search for the case number misses the report, and its summary reports the wrong number.
   - Tesseract has English data only (`langs: eng`).
8. **`/due-soon` lists a train ticket's travel date with its price** as if it were due (`Travel date | 49,90 EUR`).

Smaller:
- bubble answers run longer than 3 sentences (§1e);
- "Mental hearing" for *mündliche Verhandlung* in the court order's deadline text.
