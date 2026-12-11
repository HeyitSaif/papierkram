# Browser walk, 11 Dec 2026: the four demo stories on the final build

Papierkram is a local AI file brain: it reads the user's paperwork on this laptop, prepares work as cards ("Prepared for you"), and answers questions about the files in a chat on the left. Every story below runs on its own test brain made from invented demo files (no real person's data).

## Rules for the walker
- Load the `ego-browser` skill first and use a **new task space of your own**. Browse `127.0.0.1` only, never `localhost`.
- **Never click a button that copies to the clipboard** ("Copy", "Copy transfer"): it opens a permission prompt that blocks the browser. Don't click "Calendar" either (it downloads a file). "Print" opens a page: you may open it, then close it.
- Don't click "Mark paid", "Done" or "Dismiss": they change the test brain. Don't drop or upload files.
- No passwords, no e-mail addresses, nothing outside 127.0.0.1.
- Chat answers come from a small local model and can take 5 to 20 s: wait up to 60 s for an answer before calling it a failure.
- Screenshot each step into `notes/walk-2026-12-11/<story>/` (01_dashboard.png, 02_card.png …).

## Steps for each story
1. Open `http://127.0.0.1:<port>/dashboard`. Screenshot. Check:
   - the trust line ("On this Mac" or "Nothing is uploaded") is visible;
   - the find box and the inbox drop card sit above "Prepared for you";
   - the deadlines panel shows the groups Overdue / This week / Later, with amounts where there are amounts.
2. **Prepared for you:** compare the cards with the expected list below (title, ready/blocked). For a blocked card, check the reason is shown in plain words. Check nothing is cut off or overflows the card, and that the IBAN stays on one line.
3. Open one card's source link ("From …"). The file view must show the document itself (image or PDF page, **not a broken image icon**) and the Facts panel. Go "Back to overview".
4. **Find box:** type the search word below. Results must appear while typing, and clicking one opens the file.
5. **Chat:** ask the two questions below, one after the other, in the "Ask your files…" box. Each answer must contain the expected facts and name the files it used. Note how many seconds each answer took.
6. Note anything that looks broken, confusing, misspelt, or wrong for a judge watching (layout, wrong language, English/German mix, invented facts, an id like f_ab12c instead of a title).

## The four stories
| Story | URL | Expected cards | Find box | Chat question 1 → must contain | Chat question 2 → must contain |
|---|---|---|---|---|---|
| expat (Tom Mathew, new in Berlin) | http://127.0.0.1:3011/dashboard | "Pay 63,08 € to Beitragsservice" (ready); "Letter to Krankenkasse Spree…" (blocked: passport photo missing); "Appointment 12.01.2027: 4 of 7 documents ready" | `Rundfunk` | "Did I pay the Rundfunkbeitrag?" → says no payment, 63,08 | "What do I need for my Blue Card appointment, and what's missing?" → passport photo (Passfoto) |
| household (Erika Beispiel) | http://127.0.0.1:3012/dashboard | Pay 133,40 Stadtwerke (ready); Pay 386,75 Meyer (ready); Pay 44,99 NetzPlus (blocked: IBAN fails its checksum); Pay 1.250,00 Lena Park (blocked: IBAN checksum) | `Meyer` | "What do I have to pay in the next two weeks?" → 44,99, 133,40, 386,75 | "Which invoices are already paid?" → the bookshop (Buchhandlung) receipt |
| patient (Max Mustermann, GP practice) | http://127.0.0.1:3013/dashboard | "Letter to Muster BKK: send discharge letter" (ready) | `Ramipril` | "Which medication was changed?" → Ramipril, 5 mg | "What does the health insurer need, and by when?" → 22.12 (22 Dec) |
| lawyer (Kanzlei Hartmann, case 12 O 345/26) | http://127.0.0.1:3014/dashboard | no cards (fine) | `Baufix` | "When must we answer the court in 12 O 345/26?" → 23.12.2026 and the hearing 03.02.2027 | "Who is the witness for the water damage?" → Petra Albers |

Also for patient: the deadlines panel should show 02.01.2027 (ECG/echo). For lawyer: 23.12, the written reply to the court. If you see the label "Mental hearing" anywhere, report where.

## Report
Write `notes/walk-2026-12-11/<story>.md` per story: a table with step, PASS/FAIL, what you saw (quote the answer's key sentence), seconds, and the screenshot name. End with a list of problems, worst first. **PASS** means: the expected cards and facts are there, no broken previews, nothing overflowing, no invented fact.
