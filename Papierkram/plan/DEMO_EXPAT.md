# Demo story: an expat in Berlin (proactive v2)

Owner: Gökhan (story, pitch). Data: `demo-data-expat/` (16 invented files), made by `scripts/make_demo_expat.py`.
**Test files only.** Every person, firm and number is invented (IBANs pass the mod-97 checksum, so payment cards and QR codes work, but their bank codes start with 0, which no German bank has: Priya `DE07 0909 0014 2620 4471 08`, Beitragsservice `DE72 0909 0027 0049 2718 30`).

## The problem we show

Priya Nair, a software engineer from Bengaluru, moves to Berlin on 1 Sept 2026 with a Blue Card job.
- The letters come in German. She can't read them well, and the systems (Anmeldung, Steuer-ID, Krankenkasse, Rundfunkbeitrag, Ausländerbehörde) are new to her.
- Today she photographs each letter and asks ChatGPT. That hands her tax ID, health-insurance number, salary and IBAN to a cloud service.
- Each chat starts from zero. Nothing connects the reminder in November to the registration in October, or the appointment checklist to the papers she already has.

## What Papierkram does instead

1. **Reads everything and remembers it:** a knowledge base that grows over months, per person, office and case.
2. **Tools that fetch the right facts quickly:** search, deadlines, linked files, all on the laptop.
3. **Guides her without anything leaving the laptop:** it explains each letter in English, says what to do next, and has the draft ready.

The same engine serves a law firm (case files) or a practice (patient letters): data that must stay local.

## The files, in the order they arrive

| # | File | What it is | Facts the brain should keep |
|---|---|---|---|
| 1 | `2026-09-01_arbeitsvertrag_auszug.pdf` | Job contract (excerpt) | Nordlicht Software GmbH, start 01.09.2026, probation until **28.02.2027**, 72.000 €/yr |
| 2 | `2026-09-08_wohnungsgeberbestaetigung_foto.jpg` | Landlord's confirmation (phone photo) | Hausverwaltung Spreeblick, move-in 01.09.2026, register within 2 weeks |
| 3 | `2026-09-14_anmeldebestaetigung_buergeramt.pdf` | Registration confirmation | Address, **religion: römisch-katholisch** (the cause of the church tax, see #10) |
| 4 | `2026-09-22_brief_steuer_id_foto.jpg` | Tax ID letter (photo) | Steuer-ID 81 234 567 890 (sensitive) |
| 5 | `2026-09-25_krankenkasse_mitgliedsbescheinigung.pdf` | Health insurance membership | Krankenkasse Spree, Versichertennummer N184402917, health card needs a photo |
| 6 | `2026-10-05_rundfunkbeitrag_anmeldung.png` | Broadcasting fee registration | Beitragsnummer 492 718 305, 55,08 € per quarter, first due 15.10.2026 |
| 7 | `2026-10-20_auslaenderbehoerde_einladung_foto.jpg` | Blue Card appointment (photo) | **12.01.2027 09:30**, 7 documents to bring, 100 € fee |
| 8 | `2026-10-28_voice_memo_call_with_landlord.m4a` | Her English voice memo | Rent 960 + 190 Nebenkosten = 1.150 €; plumber letter to come |
| 9 | `2026-11-10_rundfunkbeitrag_zahlungserinnerung.pdf` | Payment reminder | **63,08 € by 15.12.2026** (55,08 + 8,00 late fee), threat of enforcement |
| 10 | `2026-11-26_hausverwaltung_handwerkertermin.png` | Plumber/heating visit | **16.12.2026 08–12**, key to the office by 15.12 |
| 11 | `2026-11-30_gehaltsabrechnung_november.pdf` | Payslip | Net 3.346,48 €, **church tax 114,44 €/month**, IBAN |
| 12 | `2026-12-02_krankenkasse_anforderung_einkommen_foto.jpg` | Insurer asks for documents (photo) | Proof of income + photo **by 18.12.2026** |
| 13 | `2026-12-05_chat_export_colleague_tips.txt` | WhatsApp tips from a colleague | Moving costs deductible; voluntary tax return by 31.07.2027; leaving the church at the Amtsgericht (~30 €) |
| 14 | `2026-12-07_rechnung_umzug.pdf` | Moving company invoice | 1.240 € paid 02.09.2026, keep for the tax return |
| 15 | `2026-12-09_kontoauszug_november.pdf` | Bank statement November | Rent, salary, **no payment to the Beitragsservice** |
| 16 | `2026-12-10_voice_memo_todo_before_christmas.m4a` | Her to-do voice memo | Insurer by 18th, radio fee unpaid, needs a biometric photo, church tax, **offsite on 16.12** |

## The proactive moments (what v2 should show without being asked)

| When this arrives | Papierkram connects | And has ready |
|---|---|---|
| #9 reminder | #6 (same Beitragsnummer) and #15 (no payment in November) | "You haven't paid the broadcasting fee. Pay **63,08 €** by 15.12. If you don't, they can enforce it." Transfer text with recipient, amount and reference `492718305`; a calendar entry; a suggestion to set up direct debit |
| #7 appointment | #1, #2, #3, #5, #11 already in the brain | Checklist for 12.01.2027: ✓ contract, ✓ landlord confirmation, ✓ registration, ✓ insurance proof, ⚠ only **1 of 3** payslips so far (Dec and Jan follow), ✗ passport (bring it), ✗ **biometric photo** (missing, also needed for #5/#12). Calendar entry plus a reminder 1 week before |
| #11 payslip | #3 (religion: rk) and #13 (colleague's tip) | "You pay **114,44 €/month church tax** because you registered as Catholic. To stop it: leave the church at the Amtsgericht (~30 €), as Lukas suggested." |
| #12 insurer | #11 payslip, #5 Versichertennummer | Draft reply (German, with her English translation), with the payslip attached and the Versichertennummer filled in. Due 18.12; photo still missing |
| #10 plumber | #16 voice memo (offsite on 16.12) | **Clash**: "You're at the team offsite on 16.12. Drop the key at Spreeblick by 15.12." Draft short German email to the Hausverwaltung |
| #14 moving invoice | #1 (moved for the job, no refund from employer), #13 | Starts a "Tax return 2026" folder: moving costs **1.240 €** deductible; deadline for the voluntary return 31.07.2027 |
| Any file | Masking | Digests show only the last 4 characters of the Steuer-ID, Versichertennummer and IBAN. The pitch line: "ChatGPT would have seen all of this; Papierkram sent **0 bytes**." |

## Questions for the demo, with the right answers

| Question (English, as Priya asks) | Right answer | From |
|---|---|---|
| What do I have to do before Christmas? | 15.12 pay 63,08 € broadcasting fee; 15.12 key to Spreeblick (plumber 16.12, she's away); 18.12 payslip + photo to the Krankenkasse | #9 #10 #12 #16 |
| Did I pay the Rundfunkbeitrag? | No: reminder of 10.11, and no debit on the November statement | #9 #15 |
| What do I need for my Blue Card appointment, and what's missing? | 7 items; missing: biometric photo, passport (bring), 2 more payslips | #7 + brain |
| Why is my net salary lower than my colleague's? | Church tax 114,44 €/month, because she registered as Catholic | #11 #3 |
| What's my tax ID? | 81 234 567 890 (shown locally only) | #4 |
| What can I deduct in my tax return? | Moving 1.240 €; maybe the German course 180 € | #14 #15 #13 |
| When does my probation end? | 28.02.2027 | #1 |
| What did the landlord say on the phone? | Rent 960 + 190 = 1.150 €; heating repair; plumber letter to come | #8 |
| Was heißt "Säumniszuschlag"? | Late fee, here 8,00 € | #9 |

## How to load it

```bash
cd papierkram-api && uv run python ../scripts/make_demo_expat.py    # writes demo-data-expat/ (already committed)
```
Upload the 16 files in order on the web app, or all at once with `POST /ingest`. For a live demo, upload #1–#8 beforehand and
drop #9–#16 on stage, so each proactive moment happens in front of the judges.

Test this on a separate brain before you change the shared one (see `DEMO_PLUS.md`: second API on :8766).
