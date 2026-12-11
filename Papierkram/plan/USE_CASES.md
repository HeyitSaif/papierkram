# Use cases: four real people, tested on the real backend

**Test files only.** Every person, number and letter here is invented (`demo-data-expat/`, `demo-data-plus/`). Never Saif's own files.

Four stories, each on **its own brain**, so one person's facts never show up in another person's answers:

| # | Who | What they need | Brain |
|---|---|---|---|
| 1 | **Priya**, new in Berlin | getting ready for her Blue Card appointment at the Landesamt für Einwanderung | `expat` (16 files) |
| 2 | **Erika**, running a household | bills: one paid, one overdue, one received twice, a sticky note | `household` (10 files, 1 a duplicate) |
| 3 | **Dr. Krüger's practice**, patient Max Mustermann | timeline, medication, follow-up deadlines, the insurer's request | `patient` (5 files) |
| 4 | **Kanzlei Hartmann**, case Schneider ./. Baufix (12 O 345/26) | court deadline, opposing counsel, a scanned expert report, the client call | `lawyer` (7 files) |

Each story shows the three things Papierkram does:
- **summarise**: "what does this letter want from me?"
- **find**: by meaning, not file name;
- **organise**: where it filed things, which files it linked and why, what it merged.

Every answer here was produced by the real backend; nothing is written from what it should say. The capability guide [EXAMPLES_SUMMARISE_FIND_ORGANISE.md](EXAMPLES_SUMMARISE_FIND_ORGANISE.md) covers the same three abilities in general; this file is the stories.

Legend: ✅ works and is right · ⚠️ works, part of it wrong or missing · ❌ wrong · 🔨 being built.

## How this was tested (repeat it)

- **When:** 11 Dec 2026 on the M4 Pro.
- **Models:** Qwen3.5-4B (chat and vision) and 2B (extract), EmbeddingGemma 2, Moonshine, Tesseract.
- **Setup:** a scratch API on `127.0.0.1:8768`, one empty brain per story.
  - Files went in with `POST /ingest/path`.
  - Each brain was checked with `/due-soon?today=2026-12-11`, `/items/{id}` (links), `POST /drafts/rebuild?today=2026-12-11` and `/drafts` (cards), `/search` (find) and `POST /ask` (questions).
- **Code version:** files were read on main at `d8be1f9`. Cards, links, find and the questions ran again on `68c0390` (cards 8c, gap fixes from `6190987`).
- **Fixed since the test:** `fc74108` (the German dictation, story 3). Rebuilding a brain picks up that fix, and the newer filing and link rules too.
- **Timings:** wall clock, including the 4B model.

The same thing on the live API, for a recording (this needs Saif's go-ahead, because `use` restarts `:8765`):
```bash
./scripts/demo_brain.sh build all      # one brain per story in data/brains/<story> (temp API on :8771)
./scripts/demo_brain.sh use expat      # :8765 now serves Priya's brain; cards and links rebuilt at start
./scripts/demo_brain.sh today 2026-12-11   # cards as if today were the hackathon day
./scripts/demo_brain.sh use main       # back to the normal demo brain
```

**Where each step happens:**
- **Web app** (`:3000/dashboard`): the overview (deadlines, recent files, "Prepared for you" cards) and the chat with its canvas (viewer, grid, timeline).
- **Bird** (`papierkram-overlay`, Matteo): ask from anywhere, drop a file on it, what's due, fill a PDF form, "what's on my screen".
- **API:** [API_GUIDE.md](API_GUIDE.md) §4–4d and [BRAIN_HUB.md](BRAIN_HUB.md).

---

## 1. Priya: Blue Card appointment at the Landesamt für Einwanderung

**Who and why local:**
- Priya Nair is a software engineer who moved to Berlin on 01.09.2026. She doesn't read German well.
- Her folder holds her tax ID, insurance number, IBAN, payslip, religion entry and the Ausländerbehörde invitation.
- Pasting that into a cloud chatbot sends her whole identity abroad.
- Papierkram reads it on her laptop and **sends 0 bytes out**. Digests mask the Steuer-ID, Versichertennummer and IBAN to the last 4 characters.

**Files:** all 16 in `demo-data-expat/`. The table with the facts is in [DEMO_EXPAT.md](DEMO_EXPAT.md). The key ones:
- `2026-10-20_auslaenderbehoerde_einladung_foto.jpg`: the invitation, a phone photo. 12.01.2027 09:30, Raum 214, 7 documents, 100 €.
- `2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg`: the insurer wants income proof **and a photo** by 18.12.
- `2026-11-30_gehaltsabrechnung_november.pdf`: the only payslip so far.
- `2026-12-10_voice_memo_todo_before_christmas.m4a`: "I still need a biometric photo…".

**Read time:** all 16 files were ready in **105 s**. 0 needed review.

### Step by step

| # | Priya does | Where | API | What she sees (real) |
|---|---|---|---|---|
| 1 | Drops the 16 files (or the folder) | web drop zone / bird / `~/Papierkram Inbox` | `POST /ingest` (or `/ingest/path` on the laptop) + SSE `/events` | each file: Received → Reading → Filed. Findable by its words in about 1 s |
| 2 | Opens the dashboard the next morning | web overview | `GET /due-soon?days=14`, `GET /drafts` | the cards below, plus 15.12 key handover, 16.12 plumber, 18.12 insurer |
| 3 | Clicks the Blue Card card | web card → canvas viewer | `GET /drafts/{id}`, `GET /items/{id}` | checklist, the invitation photo, the "why" line |
| 4 | Asks "what do I still need?" | web chat or bird | `POST /api/chat` (bird: `client:"bubble"`) → `/ask` context | answer with the files used |
| 5 | Calendar → adds 12.01 | card button | `GET /drafts/{id}/ics` | an `.ics` file for her calendar |
| 6 | Prints the letter to the Krankenkasse once she has the photo | card | `GET /drafts/{id}/letter` / `print` | German letter with an English gloss |

### The cards ("Prepared for you", built by code, no model text) ✅

| Card | State | Checks (real) | Why line (real) |
|---|---|---|---|
| **Appointment 12.01.2027: 4 of 7 documents ready** | ready | date in the future ✓, weekday matches (Tue) ✓ | "Landesamt für Einwanderung Berlin: Tue 12.01.2027, 09:30, Raum 214, Friedrich-Krause-Ufer 24… Still to get: ein aktuelles biometrisches Passfoto, die letzten drei Gehaltsabrechnungen. Bring the originals. Fee 100,00 Euro." |
| ↳ checklist | | have: Arbeitsvertrag, Wohnungsgeberbestätigung, Anmeldebestätigung, Krankenversicherung · **partial**: 3 payslips (1 of 3) · **missing**: biometric photo · **bring**: passport | |
| **Pay 63,08 € to Beitragsservice** | ready | IBAN mod-97 ✓, 55,08 + 8,00 = 63,08 ✓, not paid ✓, due in the future ✓ | "…Linked to 'Rundfunkbeitrag: Anmeldung' (same reference 492718305). No payment to Beitragsservice in your statement 'Spreebank Account Statement November 2026'." |
| **Letter to Krankenkasse Spree: send latest payslip and passport photo** | **blocked** | reference present ✓, enclosures found ✗ (photo), due in the future ✓ | "…Still missing: a passport photo. 'Invitation to Interview – EU Blue Card' needs a passport photo too." |

The two letters that both want a photo are connected **by code**: the Blue Card card and the insurer card each point to the other. That is the proactive moment for the pitch.

### Questions (POST /ask, real answers)

| Question | Time | Answer (short) | |
|---|---|---|---|
| What do I need to bring to my Blue Card appointment, and what is still missing? | 11.8 s / 16.6 s | lists all 7 documents in English + German; missing: the biometric photo (quotes the voice memo) and payslips | ⚠️ on the second run it also called the health insurance proof "missing" (the card correctly says ✓) |
| When and where is my appointment at the Landesamt für Einwanderung, and what does it cost? | 2.2 s | Tue 12.01.2027, 09:30, Room 214, Friedrich-Krause-Ufer 24, 100 € (EC-Karte) | ✅ |
| How many payslips do I have, and how many does the Ausländerbehörde want? | 6.3 s | "1 payslip… I can't find how many the Ausländerbehörde wants" | ❌ the invitation says three; the card knows (1 of 3), `/ask` doesn't use the card |
| Which other letter also asks me for a passport photo, and by when? | 5.2 s | Krankenkasse Spree, 18.12.2026, with income proof | ✅ |
| What do I have to do before Christmas? | 8.1 s | 15.12 pay 63,08 €; 15.12 key to the Hausverwaltung; 16.12 heating repair; 18.12 insurer | ⚠️ right list, but it doesn't say she is away at the offsite on 16.12 (the clash) |
| Did I pay the Rundfunkbeitrag? | 7.1 s | No: the 10.11 reminder, 63,08 € (55,08 + 8,00), by 15.12, enforcement threatened | ✅ (but it doesn't cite the bank statement; the card does) |
| Why do I pay church tax, and how can I stop it? | 0.9 s | "I can't find information…" | ❌ the payslip (114,44 €), the registration (rk) and the colleague's tip are all in the brain, and linked |

### Summarise ✅

- "What does the letter from the Krankenkasse in December want from me?" (6.7 s): income proof and a photo for the health card, by 18.12.2026, with the file named. ✅
- "Summarise everything I have about my Blue Card appointment." (17.5 s): date, place, reference LEA-2026-0471-BK, fee, the 7 originals, and "photo: action needed (voice memo)". ✅

### Find (by meaning, `GET /search`, no model) ✅

| She types | Top 3 | Time |
|---|---|---|
| the letter about my flat key | voice memo (landlord) · to-do memo · **Hausverwaltung notice** | 20 ms ⚠️ the notice is 3rd |
| my tax ID letter | **tax ID letter** · to-do memo · registration | 19 ms ✅ |
| the voice memo where I talk to my landlord | **landlord memo** · to-do memo | 23 ms ✅ |
| Blue Card appointment invitation | **invitation photo** · to-do memo · insurance | 16 ms ✅ |

### Organise ✅

**Filed** to `<category>/<YYYY-MM>/<date>_<title>`, for example:
- `letters/2026-10/2026-10-20_invitation-to-interview-eu-blue-card.jpg`
- `work/2026-11/…_entgeltabrechnung-november-2026.pdf`
- `health/2026-12/…_krankenkasse-spree-request-for-income-proof.jpg`
- `tax/2026-09/…_tax-id-notification-letter.jpg`

**Linked**, with the reason (`GET /items/{id}` → `related[]`):

| File | Linked to | Because |
|---|---|---|
| Beitragsservice reminder | registration + bank statement | same reference 492718305, same org Beitragsservice |
| Payslip | bank statement · tax ID letter · registration | same IBAN …7108 · same Steuer-ID · **same fact religion: rk** (the church-tax link) |
| Krankenkasse request | membership certificate | same reference N184402917 |
| Hausverwaltung notice | landlord confirmation | same org Spreeblick GmbH, same person K. Lindner |
| Moving invoice | 3 files | ⚠️ no reason given (empty `why`) |

---

## 2. Erika: household bills

**Who and why local:** Erika Beispiel keeps the household's paper: internet, power, heating, car insurance, a freelancer's invoice. Bills carry her address, contract numbers and IBANs, and nothing about paying a bill needs a cloud.

**Files** (`demo-data-plus/`):
- `rechnung_netzplus_internet.pdf` (44,99 €, due 14.12) and `scan_rechnung_netzplus_kopie.pdf` (**byte-identical copy**);
- `mahnung_stadtwerke.png` (2nd reminder, 133,40 € incl. 5 € fee, by 16.12, originally due 20.11);
- `rechnung_heizung_meyer.jpg` (386,75 €, due 20.12, dark and tilted photo), `notizzettel_handschrift.png` (sticky note), `haushalt_todo.md`;
- `rechnung_buchhandlung_bezahlt.pdf` (already paid), `beitragsrechnung_kfz_versicherung.pdf` (612,30 €, debited 01.01), `invoice_lena_park_design_scan.pdf` (€1,250, image-only scan), `bahnticket_hamburg.png`.

**Read time:** 9 files ready plus 1 duplicate. The total wasn't measured: my test script kept waiting for the duplicate as if it were a tenth file. The other brains took 47–105 s.

### Step by step

| # | Erika does | Where | API | What she sees (real) |
|---|---|---|---|---|
| 1 | Drops the pile, including the copy of the internet bill | web / bird | `POST /ingest` | the copy comes back `"duplicate": true` at once, so it isn't filed twice ✅ |
| 2 | Opens the dashboard | overview | `/due-soon`, `/drafts` | 14.12 NetzPlus 44,99 · 16.12 Stadtwerke 133,40 · 20.12 Meyer 386,75 · 23.12 Lena Park 1.250 · 01.01 KFZ 612,30 |
| 3 | Taps a pay card → Copy / EPC QR | card | `GET /drafts/{id}/epc` | the transfer data for her banking app |
| 4 | Asks the bird "is anything overdue?" | bird | `/api/chat` → `/due-soon` | see the answers below |

### Cards ⚠️

| Card | State | Checks |
|---|---|---|
| Pay 44,99 € to NetzPlus GmbH | **blocked** | IBAN mod-97 ✗: the demo IBAN in this file is invalid, so blocking is correct, but the stage shows a blocked card |
| Pay 133,40 € to Stadtwerke Musterstadt | ready | sum ✓ (128,40 + 5,00); IBAN not found on the photo |
| Pay 386,75 € to Heizung & Sanitär Meyer | ready | sum ✓; IBAN not found on the photo |
| Pay 1.250,00 € to Lena Park Design | **blocked** | IBAN mod-97 ✗ (same cause) |

No card for the car insurance (direct debit, correct). The bookshop invoice is paid, so it gets no card (correct).

### Questions

| Question | Time | Answer (short) | |
|---|---|---|---|
| What do I have to pay in the next two weeks? | 3.6 s | 14.12 44,99 · 16.12 133,40 · 20.12 386,75 · 23.12 1.250 · total 1.815,14 €; leaves out the train ticket and the birthday call | ✅ |
| Is anything overdue? | 1.1 s | "No, nothing is overdue." | ❌ the Stadtwerke reminder was due 20.11; the due list only has the new date 16.12 |
| Did I get the internet bill twice? | 6.4 s | "No… only one invoice exists" (and notes the 39,99 vs 44,99 tariff question from the to-do) | ❌ the duplicate was caught on upload, but `/ask` doesn't know |
| Which invoices are already paid? | 5.6 s | the bookshop receipt ("Diese Rechnung ist bereits bezahlt"), the others unpaid | ✅ |
| How much is the heating repair from Meyer, and when is it due? | 1.7 s | 386,75 €, 20.12.2026 | ✅ |
| What is on my sticky note? | 4.3 s | 23.12 "transfer 386,75 € to Meyer (Baufix)", 19.12 call Mama, Ramipril prescription | ⚠️ it mixes two lines: 23.12 is the court deadline; pay Meyer is a separate line |
| What is on my household to-do list? | 6.3 s | lists the due list (bills, train, call) | ⚠️ it answers from the due list, not from `haushalt_todo.md` (tariff check etc.) |

### Summarise

- "Summarise my open bills." (10.4 s): Stadtwerke 133,40 (128,40 + 5 fee, Vertragskonto), Lena Park 1.250 (§288 BGB interest), NetzPlus 44,99, … ✅
- "What does the letter from the Stadtwerke want from me?" (5.9 s): pay 133,40 € by 16.12, or the power and gas may be cut off. ✅ (it doesn't say it is the 2nd reminder of a 20.11 bill)

### Find ✅

| She types | Top 1 | Time |
|---|---|---|
| the heating repair bill | Meyer photo | 12 ms |
| internet bill | NetzPlus PDF | 9 ms |
| the note I wrote by hand | sticky note | 9 ms |
| car insurance | KFZ Beitragsrechnung | 19 ms |

### Organise ⚠️

- **Merged:** the NetzPlus copy is not filed again (same sha256). ✅
- **Filed:** `bills/` NetzPlus + Lena Park · `letters/` Stadtwerke Mahnung · `receipts/` Meyer + bookshop · `notes/` sticky note + to-do · `travel/` train ticket · `work/` **KFZ insurance** ⚠️ (should be bills/insurance). These files were read before the category rules in `6190987`; rebuild to re-file them.
- **Linked:** Meyer invoice ↔ sticky note (same org Heizung & Sanitär Meyer) ✅.
  - ⚠️ All bills were also linked to each other by "same person Erika Beispiel", the owner. `68c0390` fixes that for files read after it; this brain was read before.

---

## 3. Dr. Krüger's practice: patient Max Mustermann

**Who and why local:**
- A GP practice keeps patient letters, lab results and the doctor's dictation.
- Health data can't go to a US cloud without a lot of paperwork: GDPR Art. 9 and medical confidentiality (§203 StGB).
- On a practice laptop it never leaves the room.

**Files** (`demo-data-plus/`):
- `entlassbrief_klinikum_fax.png`: discharge letter, as a fax;
- `laborbefund_mustermann.pdf`: lab report, 28.11;
- `ueberweisung_kardiologie.png`: cardiology referral, 05.12, "within 4 weeks";
- `brief_krankenkasse_unterlagen.png`: insurer wants papers by 22.12;
- `diktat_hausarzt_mustermann.m4a`: German dictation.

**Read time:** 5 files ready in **64 s**.

### Step by step

| # | Practice does | Where | API | What they see (real) |
|---|---|---|---|---|
| 1 | Drops the fax, lab PDF, referral and dictation | web / bird | `POST /ingest`, `/events` | filed under `health/` and `letters/` |
| 2 | Asks "Show Max Mustermann's timeline" | web chat → canvas timeline | `/api/chat` → `search_files`, `get_deadlines` | see below |
| 3 | Sees the insurer letter card | dashboard | `/drafts` | "Letter to Muster BKK: send discharge letter", ready |
| 4 | Prints the cover letter with the discharge letter | card | `/drafts/{id}/letter` | German letter, filled from the files |

### Due list (`/due-soon?today=2026-12-11`) ✅

| Date | What | From |
|---|---|---|
| 27.11 (overdue) | GP follow-up within 1 week | discharge letter: right, but it's in the past, probably already done |
| 22.12 | send the papers to the insurer | insurer letter |
| 01.01.2027 | chest X-ray check (6 weeks) | discharge letter |
| 02.01.2027 | long-term ECG + echo **within 4 weeks of 05.12** | referral (date computed by code) |

The lab check "in 3 months" → about 28.02.2027 is in the answers (below) but **not** in the due list.

### Card

- **Letter to Muster BKK: send discharge letter**: ready. Checks: reference ✓, enclosure (Entlassbrief) found ✓, due date ✓.
- ⚠️ The insurer also asks for the sick-note continuation from 21.11 (AU-Folgebescheinigung). The card only lists the discharge letter.

### Questions

| Question | Time | Answer (short) | |
|---|---|---|---|
| Show Max Mustermann's timeline. | 6.5 s | (in German) 28.11 labs: HbA1c 6,1 %, CRP falling; 05.12 cardiology referral; 10.12 "call with the Finanzamt" | ❌ the hospital stay and the insurer letter are missing; the dictation was misheard (fixed in `fc74108`, see below) |
| Which medication was changed? | 5.2 s | Ramipril 5 mg 1-0-0 new (discharge letter 20.11) | ✅ (amoxicillin until 25.11 not mentioned) |
| What does the health insurer need, and by when? | 4.5 s | AU-Folgebescheinigung from 21.11 + discharge letter, by 22.12.2026, or sick pay stops | ✅ |
| By when must the cardiology appointment happen? | 3.6 s | by 02.01.2027 (4 weeks from 05.12) | ✅ |
| When is the next lab check? | 6.1 s | HbA1c in 3 months, so about 28.02.2027 | ✅ |
| What follow-ups are still open for Mr Mustermann? | 4.3 s | GP by 27.11, X-ray by 01.01.2027, blood-pressure log | ⚠️ leaves out the cardiology appointment; the second run said "by 19.12" for it (wrong, it's 02.01) |

**The dictation** (`diktat_hausarzt_mustermann.m4a`):
- In this run it came out as English nonsense, titled "Voice memo: call with the Finanzamt" and filed under `other/`.
- Fixed in `fc74108`: re-read, it is German, titled "Diktat: Patient Max Mustermann", filed under `health/`, and "CRP Kontrolle" finds it first.
- Rebuild the brain before showing this story.

### Summarise ✅

- "Summarise Max Mustermann's hospital stay." (16.9 s): Klinikum Musterstadt, 12.–20.11.2026; right basal pneumonia and new hypertension. Ramipril 5 mg, amoxicillin until 25.11, paracetamol as needed. GP by 27.11, X-ray by 01.01.2027, BP target < 140/90. ✅
- "What does the lab report say?" (22.5 s, in German): CRP 12,0 (falling), leukocytes 7,9, creatinine 1,1 and potassium 4,6 (fine on Ramipril), HbA1c 6,1 % (prediabetes), check again in 3 months. ✅

### Find ✅

| They type | Top 1 | Time |
|---|---|---|
| the lab values from November | lab report | 112 ms |
| the discharge letter from the hospital | discharge fax | 90 ms |
| the GP's dictation | dictation | 112 ms |
| heart specialist referral | cardiology referral | 115 ms |

### Organise ✅

**Linked** (all strong):
- discharge letter ↔ lab report ↔ referral: same person Mustermann, same Praxis Dr. med. S. Krüger;
- referral ↔ insurer letter: same org Muster BKK.

The dictation had no links in this run, because it was misheard (fixed, see above).

---

## 4. Kanzlei Hartmann: Schneider ./. Baufix GmbH (12 O 345/26)

**Who and why local:**
- A two-lawyer firm holds the client's file: court order, opposing letter, expert report, a recorded client call.
- Lawyers may not hand client secrets to a cloud provider without strict conditions (§203 StGB, §43e BRAO).
- A laptop that reads the file locally meets them.

**Files** (`demo-data-plus/`):
- `landgericht_verfuegung.png`: court order, served 09.12, answer within 2 weeks, hearing 03.02.2027;
- `schreiben_gegenanwalt_roth.pdf`: opposing counsel, 8.400 € by 15.12;
- `akte_baufix_scan_3_seiten.pdf`: 3-page image-only expert report, the case number only on page 3;
- `mandantengespraech_schneider.m4a`: English client call, two voices;
- `teamrunde_kanzlei.md`: team notes, "by Monday";
- `mietvertrag_gewerbe_kanzlei.pdf` and `dienstleistungsvertrag_it_support.pdf`: the office lease and the IT contract.

**Read time:** 7 files ready in **47 s**.

### Step by step

| # | Lawyer does | Where | API | What they see (real) |
|---|---|---|---|---|
| 1 | Drops the court order photo from the phone | bird | `POST /ingest`, `/events` | Filed; the rules pass computes 09.12 + 2 weeks = **23.12** in code |
| 2 | Opens the dashboard | overview | `/due-soon` | 14.12 roof photos (team: "by Monday") · 15.12 opposing demand 8.400 € · 18.12 defect list · **23.12 reply to the court** · 03.02.2027 hearing |
| 3 | Asks "Summarise the Baufix case" | web chat | `/api/chat` → `get_case_memory`, `read_files` | see below |
| 4 | Fills the Fristverlängerung form | bird: drop the PDF form | `/search` + `/context` + `/v1` | fields with their source file; the lawyer checks and saves (`papierkram-overlay/fixtures/…_antrag_fristverlaengerung_formular.pdf`) |

### Cards 🔨

None. There's no card skill yet for a court deadline or a reply to opposing counsel. The deadlines are right in the due list.

### Questions

| Question | Time | Answer (short) | |
|---|---|---|---|
| When must we answer the court in 12 O 345/26? | 4.7 s | in writing by 23.12.2026 (court order 09.12) | ✅ |
| When is the hearing, and where? | 2.4 s | Wed 03.02.2027, 10:00, Saal 214, Landgericht Musterstadt, Justizplatz 1 | ✅ |
| What does the opposing lawyer demand, and by when? | 4.7 s | Roth & Partner: 8.400 € by 15.12.2026 | ✅ |
| Who is the witness for the water damage? | 4.3 s | Frau Petra Albers (neighbour), damage on 02.10.2026, from the expert report | ✅ (page 3 of an image-only scan) |
| What did Mr Schneider say about paying? | 1.6 s / 7.9 s | "I can't find a statement from Mr Schneider…" | ❌ the recording has it (he won't pay until the roof is fixed); the case summary below even uses it |
| What did we agree in the team meeting, and what is due by Monday? | 2.1 s / 4.2 s | run 1: defect list by 18.12, reply by 23.12, **roof photos by Monday 14.12** ✅ · run 2: "pay 8.400 € by 15.12", meeting "on 18.12" ❌ | ⚠️ not stable |
| Which contracts can we cancel, and by when? | 6.7 s / 10.3 s | IT contract: notice by 28.02.2027 ✅ · office lease: "by 01.06.2026" / "31.05.2026" ❌ (a past date; it's 3 months' notice to a quarter end, so notice given by 31.12.2026 ends it on 31.03.2027) | ⚠️ |

The due list also labelled the hearing "**Mental hearing**", a mistranslation of *mündliche Verhandlung* (oral hearing).

### Summarise ⚠️

- **"Summarise the Baufix case for me."** (8.8 s): water damage through the chimney on 02.10.2026, witness Petra Albers, Baufix demands 8.400 €, payment held back until the repair, answer the court by 23.12, roof photos by Monday.
  - ⚠️ It writes "Bufix" and "Case No. 120.345/26", spelling from the speech-to-text.
  - ⚠️ It says the court fixed the repair costs at 6.900 €, which is wrong: 6.900 € is the client's estimate.
- **"What does the court order want from us?"** (8.0 s): written reply within two weeks of service (09.12 → 23.12.2026), hearing 03.02.2027 10:00, room 214. ✅

### Find ✅

| They type | Top 1 | Time |
|---|---|---|
| the expert report on the water damage | 3-page scan | 19 ms |
| the client call recording | Schneider recording | 16 ms |
| letter from the other side's lawyer | Roth letter | 26 ms |
| the office lease | lease | 19 ms |

### Organise ✅

- **The case holds together by its number:** expert report ↔ court order ↔ team notes are linked by "same reference **12 O 345/26**". The number is found on page 3 of the scan.
- **Linked by person:** the recording ↔ the report: "same person Frau Petra Albers".
- **Filed:**
  - `contracts/` lease + IT contract ✅;
  - `letters/` Roth;
  - `meetings/` team notes;
  - ⚠️ the court order and the recording went to `work/`, the scan to `other/`. Read before `6190987`; a case folder for 12 O 345/26 is 🔨 (V2 cases).
- ⚠️ The lease and the IT contract are linked to the Baufix letters only through "same org Kanzlei Hartmann", the firm itself. It's the same owner-name problem as Erika's, and it needs the firm's own name treated like the owner's.

---

## What works today, and what's still being built

**Safe to show on stage:**
1. Priya's three cards: appointment 4 of 7, pay 63,08 €, insurer letter blocked on the photo. Each shows its checks and its "why".
2. Dates computed by code: court 09.12 + 2 weeks = 23.12, referral + 4 weeks = 02.01, "by Monday" = 14.12.
3. Find by meaning, in 9–115 ms with no model: 15 of 16 queries put the right file first.
4. One-letter summaries in English from German letters (2–8 s).
5. Duplicates caught on upload.
6. Links with their reason: the Beitragsnummer, the IBAN, "religion: rk", the case number from page 3 of a scan.

**Gaps found (for the backend: local_ae0d7104):**

Status updated 11 Dec after the test: G5 (web chat) and G12 fixed; G4 and G9 by design; G13 narrowed. The others are open.

| # | Gap | Story | Suggestion |
|---|---|---|---|
| G1 | `/ask` doesn't read the cards: "how many payslips does the Ausländerbehörde want?" → "can't find", while the card says 1 of 3 | 1 | add the item's cards to the `/ask` context (chat already does) |
| G2 | Linked facts aren't used: church tax → "can't find", though payslip ↔ registration ↔ tip are linked | 1 | pull the `related[]` passages into the `/ask` context |
| G3 | "Did I get it twice?" → "No": the duplicate is caught on upload but not remembered | 2 | store the duplicate as a fact/event on the original |
| G4 | "Is anything overdue?" → "No": the Stadtwerke reminder's original date (20.11) isn't a deadline | 2 | **by design:** the reminder's new date 16.12 replaces 20.11, so "nothing overdue" is the intended answer |
| G5 | Recording facts are missed: "What did Mr Schneider say about paying?" → "can't find" | 4 | ✅ **web chat fixed in 81a2a65**: 6/6 on the lawyer brain (`notes/demo-flows-2026-12-11/lawyer.md`). Still open for `POST /ask`: the prompt change is only in the chat route |
| G6 | Not stable: "due by Monday" right on run 1, wrong on run 2; the lease deadline is a past date | 4 | "by Monday" is already a rules fact, so let the answer use it; cancel-by date from code (notice period + quarter end) |
| G7 | Timeline misses files (hospital stay, insurer) | 3 | timeline from `/items?sort=date_asc` per person, not top-3 search |
| G8 | Due list noise: "Register 15.09" overdue (done long ago), two lines for the 16.12 plumber, "Travel date" listed as due, "Mental hearing" | 1, 2, 4 | drop past "register within 2 weeks"-type tasks once a later file shows it done; merge the same date + org; translate labels from German |
| G9 | Demo IBANs in `demo-data-plus` fail mod-97, so NetzPlus and Lena Park cards are blocked on stage | 2 | **kept on purpose** as a demo beat ("the IBAN fails its checksum: check it before paying"); the chat now says why a card is blocked |
| G10 | Insurer card only lists the discharge letter, not the AU-Folgebescheinigung | 3 | enclosures from the letter's whole list |
| G11 | No card for the lawyer (court reply, opposing demand) | 4 | 🔨 a "deadline / Frist" card skill |
| G12 | The firm's own name links unrelated files ("same org Kanzlei Hartmann") | 4 | ✅ **fixed in d1b9e39**: the brain's own office, and an owner named at the start of an address, no longer link files. Lawyer brain 11 → 6 links, all on the case; household 8 → 2 |
| G13 | Brains read before `6190987`/`68c0390`/`fc74108` keep the old filing, links and dictation | all | links rebuild at every API start, so d1b9e39 needs no re-read. Only the **patient** brain must be re-read for the dictation fix (`./scripts/demo_brain.sh build patient`); the filing changes from `6190987` also need a re-read |

Not tested in this run: the web app and the bird in a browser (only the API they call). The dashboard's "Prepared for you" cards (`7b14db3`) and the bird's form fill were built in parallel. The next step is a browser walk-through of each story with Haiku + ego-browser.
