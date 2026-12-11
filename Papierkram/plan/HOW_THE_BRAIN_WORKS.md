# How the brain works: from a dropped file to a card

How the backend in `papierkram-api/papierkram/` handles a file, read from the code on 11 Dec 2026, after commit `25803c8` (v2 8c).
Routes and JSON shapes are in [API_GUIDE.md](API_GUIDE.md). Why it is built this way is in Fable's review
([notes/fable-index-search-2026-12-11/REPORT.md](../../notes/fable-index-search-2026-12-11/REPORT.md)).

## The principle: code decides dates and amounts, the model only reads and writes

The models **read**: Tesseract and the 4B read images and scans, Moonshine turns speech into text, the 2B pulls about 20 fields
out of the text. The models also **write**: titles, summaries, answers in the chat.

Code **decides** everything a person would act on:
- which deadlines are real and on which date;
- the amount due;
- whether a bill is already paid;
- which files belong together and why;
- what goes on a card, and whether the card passes its checks.

The reason is measured. On the 37 demo files the 2B got 15 of 50 deadlines wrong and the main amount right in 1 of 15 bills.
Checking its output against the text with fixed rules takes no model call and about 10 ms per file.

Two rules follow from this:
- **Every number on a card is written in a file.** A card shows the line it took the number from (`sources[].quote`).
- **Every link has a reason and a proof line.** For example "same reference 492 718 305", with the line in the other file that shows it.

## The pipeline, one step at a time

Steps 1–4 run in the request and answer in well under a second (`ingest.ingest_bytes`). Steps 3 (slow part) to 9 run on two
background workers (`ingest.process`). Progress goes out on `GET /events`.

**1. A file arrives.** Through an upload (`POST /ingest`), a path on the laptop (`POST /ingest/path`) or a watched folder
(`POST /watch`). The bytes get a SHA-256 hash. A file the brain already holds comes back as the old row with `duplicate: true`
and nothing new is stored. A name that matches `brain/.brainignore` is stored but marked `fenced`: no reading, no search.

**2. It is stored in the inbox.** As `brain/inbox/<id>_<slug>.<ext>`, unchanged. Its id has the form `f_` plus five characters.

**3. Fast text.** A text file is read as it is. A PDF gives its text layer and a thumbnail of page 1. A scan (a PDF with under
40 characters of text) and a photo go through Tesseract with an 8-second limit, so their words are searchable at once. Audio
is converted to 16 kHz WAV and gets a waveform thumbnail. The row goes into the database as `processing`, with a full-text
search entry.

**4. Instant vector.** EmbeddingGemma 2 (:8090) embeds the file name plus the first 2,000 characters; images and page 1 of a
PDF also get an image vector. The file can now be found by name, words and meaning. Measured: 0.06–0.1 s for text, 0.55–0.8 s
for a PDF or photo, 1.7 s for a scanned PDF.

**3, slow part (background).** The 4B (:8080) transcribes a photo or page 1 of a scan, letterhead and all. Tesseract reads every
page of a scan. If the 4B is busy or down, Tesseract's text is used. Audio gets 30-second audio vectors (5 s overlap), then
Moonshine (:8091) transcribes it in German or English, picking the language itself.

**5. Extraction.** The 2B (:8081) fills the fields of the file: title, summary, category, sender, people, organisations, places,
reference numbers, dates, deadlines, money, actions, urgency, keywords, questions. These are the "verticals" in
`GET /items/{id}`. It is two calls at the same time: a short card (title, category, summary), which goes out at once as
`status: "card"`, and the details.

**5b. Rules pass (`rules.py`, no model).** Code checks the 2B's output against the text:
- **Document date:** a date in the file name (`2026-11-10_…`) wins over the model's.
- **Deadlines:** each one the model found is **kept** (its date is written in the text and is not the letter's own date),
  **fixed** (moved to the date the text computes, e.g. "binnen zwei Wochen ab Zustellung am 09.12.2026" → 23.12, "by Monday"
  counted from the letter's date) or **dropped** (written nowhere: invented). A start date ("Vertragsbeginn") on or before
  the letter's date is not a deadline. A row whose date is simply written in the text gets `source: "text"`. A row whose
  date the text computes gets `source: "rule"` plus `basis`: the phrase and the date it counts from.
- **Amount due:** the largest amount on a "Gesamtbetrag / zu zahlen / offener Betrag / total / amount due" line, else the
  largest amount in the text. It goes first in `money`, with `source: "rule"`.
- **Paid marker:** words like "dankend erhalten", "bereits bezahlt", "wird per Lastschrift abgebucht", "paid in full" set
  `paid`. A paid bill leaves the due list and gets no payment card.

The rules never add a deadline the model missed: they only keep, move or drop the model's rows.

**6. Filing.** The file moves to `brain/<category>/<YYYY-MM>/<date>_<title-slug>.<ext>`. The date is the document date, else the
date in the file name, else the file's modification date. The bytes are never changed.

**7. Digest.** A markdown digest is written next to the file (`….digest.md`) and a row is added to `brain/INDEX.md`. Both are
readable without the app.

**8. Index.** One transaction writes the file's row, its search text (title, references, names, keywords, summary, full
text), its facets (sender, people, orgs, places, references, money) and its deadlines. Pages, audio lines and windows of long
text become chunks. The file's summary, keywords and text, and every chunk, are embedded again.

**9. Links, then cards, then "ready".**
- `memory.rebuild()` recomputes the links between all files (milliseconds for hundreds of files).
- `proactive.after_ingest(id)` builds or refreshes the cards of the new file, of the files linked to it and of every open card.
  A bank statement arriving can update a payment card; a payslip arriving can tick a checklist item.
- A card whose content changed goes out on `/events` as a named `draft` event.
- Only then does `/events` send `status: "ready"`.

Links and cards never fail an ingest: an error there is logged and the file is still `ready`.

At API start (`proactive.startup`) the links and all cards are rebuilt once, for brains read in before this code existed.

## How files are linked (`memory.py`)

Two files are linked when they share something rare. Each shared thing adds `weight × idf` to the pair's score; idf is
`ln(1 + N / files that have it)`, so a reference number two files share counts more than a word ten files share.

| What | Weight | Example |
|---|---|---|
| `ref`: the same reference number, from the text and from the model | 3.0 | Beitragsnummer 492 718 305 in the registration and the reminder; IBANs too |
| `fact`: the same fact under different labels | 3.0 | "Religion: römisch-katholisch" on the registration = "KiSt-Merkmal: rk" on the payslip |
| `org`: the same organisation, by a distinctive word | 1.5 | "Spreeblick"; one typo allowed when one side is a voice memo |
| `person`: the same surname and initial | 1.5 | "Dr. J. Hartmann" = "Dr. Hartmann" |
| `term`: a rare topic word in both texts | 1.0 | Kirchensteuer, Rundfunkbeitrag, Beitragsservice, Umzug |

Details:
- References are folded before comparing (O→0, l and i→1), so an OCR slip still matches.
- A file that only **mentions** a name or number in its text counts half. Two files that only mention it are not linked.
- Anything in more than max(5, 25 % of the files) is a **hub**, the owner's own name for example, and links nothing.
- A pair is stored when its score is at least 1.5. It is stored with every reason (`why`), the score (`weight`) and the line in
  the other file that shows the strongest reason (`passage`).

**Superseded dates.** A file whose reference number also appears in a **newer** file that still has an open date is
superseded: the reminder replaces the first bill. Its past dates leave the due list and it gets no payment card, so one debt
is not shown twice.

## How questions are answered

**"What do I have to pay / what is due / anything overdue / what before Christmas?"** These go to the open-deadline list,
not to search (`POST /ask` answers with `search.mode: "due"`):
- The list skips paid bills, superseded dates and ticked-off deadlines.
- It merges the same date mentioned by several files of one matter into one row, with the others in `also`.
- Each row shows the amount due from the rules pass.
- How far it looks: "before Christmas" to 24.12, "this week", "next week", "this month", "next 3 weeks"; otherwise 30 days,
  plus everything overdue up to 60 days back.
- A question in the past tense ("did I pay…?", "habe ich schon…") is a lookup, so it goes to search.

The chat route's `get_deadlines` tool reads the same list (`/due-soon`).

**Everything else** goes to hybrid search: words (BM25) and meaning (vectors), fused. The top three files are read with their
facts, their text and their linked files with the reason and proof line, and the 4B answers from that, naming the files.

## Cards (`proactive.py`)

Cards are built by code, not by the model. Two kinds exist today.

**pay-invoice.** Built when a file has:
- an amount due from the rules;
- payment words ("überweisen", "Zahlungserinnerung", "amount due", …);
- an open deadline;
- no paid marker;
- no newer letter with the same reference;
- and it is not itself a bank statement.

The card fills payee, IBAN, amount, reference and due date from the text. It checks:
- the IBAN's checksum (mod 97);
- whether two other amounts in the letter add up to the amount due;
- whether a linked bank statement, dated on or after the bill, has a booking with this amount or payee;
- whether the date is still ahead.

A bad IBAN or a possible payment in the statement makes it `blocked`: shown in amber, never hidden.

**appointment-checklist.** Built when a letter has "Termin: <date>, <time> Uhr" in the future and a list under "Bitte bringen
Sie mit / folgende Unterlagen / please bring". Each item on the list gets a state:
- `have`: a file in the brain matches its name;
- `partial`: "1 of 3 in your brain" when the list asks for several;
- `bring`: originals such as a passport;
- `missing`: not in the brain. A missing passport photo also names the other letter that asks for one.

It checks that the weekday in the letter fits the date.

The third card in the UI mock, the reply letter, is not built by the backend yet.

A card is saved only when its content changed. A card the user edited keeps the user's text, and a card the user approved or
dismissed is never reopened. Approving ticks off the file's deadline on the card's date.

## The numbers

From Fable's review (37 demo files, `demo-data-expat/` plus `demo-data-plus/`, 45 questions; M = measured):

| What | Before | After |
|---|---|---|
| Search: the right file in the top 3 | 37 of 45 questions | not changed today |
| Deadlines the 2B got wrong | 15 of 50 | 1 with Fable's prototype rules, 0 right rows lost |
| Main amount right (15 bills) | 1 | 13 with the prototype |
| Links: precision / recall against 41 same-matter pairs | 0.22 / 0.46 (any shared facet) | 0.66 / 0.98 (`memory.py`'s method) |
| Search at 5,000 files | | 14 ms per query, 37.5 MB RAM |
| Reading a file in | 10–16 s per file | not changed today |

Saif's session's test of the ported rules in `rules.py`, on the same 50 deadline rows:
- Of the 15 wrong rows, 9 are dropped, 5 are fixed to the right date and 1 stays wrong.
- None of the right rows is lost.
- The amount due is right in 14 of 15 bills.

These numbers come from the demo files, and the rules were written while looking at those files. Real letters will do worse.

## Limits

- **German OCR is missing.** Tesseract has English data only (`/system` → `langs: "eng"`), so German scans lose umlauts and
  some numbers ("12 O 345/26" → "120. 345/26"). The 4B reads photos well; Tesseract matters for later pages of scans.
- **The rules only check what the model found.** A deadline the 2B missed stays missing. Dates are German and English only.
- **The amount due is a guess by rule:** the largest amount on a total line. A letter with two totals or an amount with no
  total line can pick the wrong one.
- **Links are right two times in three.** The rest are mostly small owners under the hub cut-off (the same landlord on four
  bills). The owner is not yet excluded by name.
- **Superseded needs a reference number** as the strongest reason for the link between the two letters.
- **The bank check reads one statement:** the first linked statement dated on or after the bill.
- **Two card kinds only.** No reply letter yet; card status `stale` is listed as open but nothing sets it yet.
- **A card is never withdrawn.** When the files arrive in date order, the Rundfunk registration of 05.10 first gets its own
  payment card (55,08 €, overdue). When the reminder of 10.11 arrives, the registration is superseded and gets no new card,
  but its old card stays open next to the reminder's 63,08 € card. Seen on a scratch brain from `demo-data-expat/` on 11 Dec;
  reported to Saif's session. Until it is fixed, dismiss the old card.
- **Due questions in `/ask` use the real date.** `/due-soon?today=` and `/drafts/rebuild?today=` take a demo date; `/ask` does not.
- **Search ranking is unchanged.** Fable's fusion fix (top-1 from 32 to 41 of 45) was left out today, so as not to change
  rankings just before the demo.
- **One brain per person.** With two people's files in one brain, one person's letters answer the other's questions.
- **Reading files in is slow:** 10–16 s per file is fine for a demo and a drawer of letters, but 14–22 hours for 5,000 files.
