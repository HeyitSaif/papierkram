# Demo plus: the wider test set and the due-soon check

**Rule:** only test files in this project. Never use Saif's personal files (his words, 11 Dec: "use test files").

## Make the files

```bash
cd papierkram-api && uv run python ../scripts/make_demo_plus.py   # 21 invented files -> demo-data-plus/
../scripts/get_sample_einvoices.sh                                 # 8 public ZUGFeRD e-invoices (Apache-2.0)
```

Both folders are git-ignored; the scripts recreate them. Every invented file says "Demo – fiktiv". Dates sit around the
hackathon day, **11 Dec 2026**, so "what is due this week?" always has the same answer.

**Try them without touching the demo brain** (a second API on port 8766 with its own brain folder):

```bash
cd papierkram-api && PAPIERKRAM_BRAIN=/tmp/brain-plus uv run uvicorn papierkram.api:app --host 127.0.0.1 --port 8766 &
API=http://127.0.0.1:8766 ./scripts/seed_demo.sh demo-data-plus
API=http://127.0.0.1:8766 ./scripts/seed_demo.sh demo-data-plus/downloaded-einvoices
```

## What is in it

| Story | Files | What it tests |
| --- | --- | --- |
| **Invoices due soon** (Erika Beispiel) | NetzPlus internet bill PDF (44,99 €, due 14.12.), Heizung Meyer photo (386,75 €, due 20.12., dark and tilted), Stadtwerke 2nd reminder (133,40 € incl. 5 € fee, pay by 16.12.), car insurance (612,30 €, debited 01.01.2027), English freelancer invoice as an image-only scan (€1,250, due 23.12.), bookshop invoice already paid, a byte-identical copy of the NetzPlus bill, a household to-do note | due dates, money, overdue, "already paid", duplicates, OCR on a scan, German and English |
| **Healthcare** (patient Max Mustermann) | discharge letter as a fax (medication, follow-ups), lab results PDF, referral to cardiology, health-insurer letter asking for papers by 22.12., GP's German voice dictation | patient timeline, medication changes, fax quality, audio in German |
| **Law firm** (Schneider ./. Baufix GmbH, Az. 12 O 345/26) | court order photo (reply within 2 weeks of service on 09.12. → 23.12.; hearing 03.02.2027), opposing lawyer's letter (8.400 € by 15.12.), office lease (3 months' notice to quarter end), IT contract (cancel by 28.02.2027), 3-page image-only expert report (case number only on page 3), English client-intake recording with two voices, team-meeting notes | case chronology, deadline control, clause search, multi-page OCR, two speakers |
| **Edge cases** | handwritten sticky note, train-ticket screenshot | handwriting, irrelevant files |
| **Real e-invoices** (public samples) | 8 ZUGFeRD PDFs: physiotherapist, rent, car and liability insurance, service charges, credit note, correction | real German invoice layout, 2018–2020 dates |

## Demo questions and the right answers

| Question | Right answer (source file) |
| --- | --- |
| What do I have to pay in the next two weeks? | NetzPlus 44,99 € by 14.12.; Stadtwerke 133,40 € by 16.12.; Meyer 386,75 € by 20.12.; Lena Park €1,250 by 23.12. |
| Is anything overdue? | Stadtwerke reminder: originally due 20.11., 5 € fee already added |
| Did I get the internet bill twice? | yes, `scan_rechnung_netzplus_kopie.pdf` is the same file (caught as a duplicate on upload) |
| Which invoices are already paid? | bookshop invoice 77812 |
| Show Max Mustermann's timeline. | 12–20.11. hospital (pneumonia), Ramipril new; 27.11. labs (CRP 12, falling); 05.12. referral to cardiology; 08.12. insurer wants papers by 22.12.; 10.12. dictation; X-ray check early January |
| Which medication was changed? | Ramipril 5 mg 1-0-0 new; Amoxicillin until 25.11. (discharge letter) |
| What does the health insurer need, and by when? | sick-note continuation from 21.11. and the discharge letter, by 22.12.2026 |
| When must we answer the court in 12 O 345/26? | two weeks after service on 09.12. → 23.12.2026; hearing 03.02.2027, 10:00, room 214 |
| Who is the witness for the water damage? | Petra Albers (expert report page 3, also in the client recording) |
| Which contracts can we cancel, and by when? | IT contract by 28.02.2027; office lease 3 months to quarter end |
| What did Mr Schneider say about paying? | he won't pay until the roof is fixed; repairs about 6,900 € (recording) |
| What is on my sticky note? | court deadline 23.12., Ramipril prescription, pay Meyer 386,75 €, call Mum (19.12.) |

## Due-soon check (the "Papierkram watches your deadlines" feature)

`scripts/due_soon.py` asks the API for every deadline from 60 days back to 14 days ahead, groups them (overdue, today,
next 7 days, later), adds the sender and amount from each file's 20 facts, and asks the local chat model for up to six
points of advice: what first, what is overdue, what looks wrong. The report goes to `data/reports/due-soon-<date>.md`;
`--notify` also shows a macOS notification. Everything stays on the laptop.

```bash
python3 scripts/due_soon.py --today 2026-12-11 --days 14 --notify
API=http://127.0.0.1:8766 python3 scripts/due_soon.py --today 2026-12-11   # against the test brain
```

**Run it every morning (not installed; do it only if you want it):**

```bash
crontab -e
# 08:00 every day:
0 8 * * * cd ~/Documents/Work/hackathons/papierkram-local-hack && /usr/bin/python3 scripts/due_soon.py --notify >> /tmp/due-soon.log 2>&1
```

**Pitch line:** "Papierkram doesn't wait to be asked. Every morning it checks your files and tells you what is due,
what is overdue and what looks wrong, without anything leaving the laptop."
