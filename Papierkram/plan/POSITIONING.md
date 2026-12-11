# Papierkram: positioning starting point for Gökhan

**Owner:** Gökhan Paslı (positioning, timelines, tools, pitch deck). **Written:** 2026-12-11.
**Live doc (edit and comment there):** https://claude.ai/artifact/DB8BorVfLM3VfTvb3Tcj9R. This file is a copy from 13:30; the live doc wins if they differ.

## What Papierkram does today

Papierkram is a private AI file assistant that runs entirely on one laptop: drop in documents, ask questions, get answers that link back to the source file. It works with the Wi-Fi off. Gökhan's job is to show where that matters most and pitch it, starting with healthcare and law firms.

**What a user does:**

1. Drops in anything: letter photos, scanned PDFs, PDFs, voice memos, meeting recordings, notes.
2. A local model reads each file and answers the same 20 questions about it: sender, date, deadlines, money, reference numbers (Aktenzeichen), people, actions, items.
3. The file is filed by topic and month, with a one-page summary next to it.
4. The user chats: "What is due this month?", "What did Frau Schneider say on the phone?", "Which contract mentions a 3-month notice period?"
5. The right half of the screen answers in the best shape: the file itself, a grid, a deadline timeline, a comparison table, or the voice memo playing from the right second.

**What is measured on a MacBook Pro (M4 Pro, 48 GB), 11 Dec 2026:**

| Part | Model | Measured |
| --- | --- | --- |
| Chat, tool calls, reading photos | Qwen3.5-4B (vision) | 51 tok/s, 65 tok/s for tool calls; read 6 of 7 fields on a tax-letter photo |
| 20 facts per file as strict JSON | Qwen3.5-2B | 20 fields in 8.5 s per file |
| Search across text, images and audio | EmbeddingGemma 2 | 15 ms per text, 70–80 ms per image, 130 ms per audio clip |
| Speech to text, German and English | Moonshine (Parakeet v3 tested as an upgrade) | 0.1–0.2 s per 3–10 s clip once loaded |
| Scanned pages, fast first pass | Tesseract OCR | 10 pages in 4 s |
| Search | SQLite keyword + meaning search, fused | 13–125 ms per search |

All models fit in about 8–14 GB of memory, have no API keys and make no network calls. Every answer names the file each fact came from, and the chat refuses to show files that do not exist.

**What is not built yet (say so in a pitch, never fake it):** multi-user sharing, role-based access, audit logs, connections to practice or law-firm software (PVS, beA, DATEV, RA-MICRO), Windows/AMD-laptop packaging, and certification of any kind.

## Why local-only is the wedge

The files where AI would save the most time are the ones professionals are not allowed to upload. Doctors and lawyers are bound by professional secrecy (§203 StGB in Germany); health data is a special category under GDPR Art. 9. Every cloud AI tool therefore needs contracts, a data-processing agreement, and often a client's consent before the first file goes in. Papierkram skips that step: the data never leaves the device, so there is no third party to approve.

| Claim | Proof in the demo |
| --- | --- |
| Nothing leaves the laptop | Wi-Fi off on stage; no API keys anywhere in the code |
| It is fast enough to use | answers in 3–11 s; facts from a new file in about 9 s |
| Answers can be trusted | every fact names its file; invented file ids are refused |

Check the exact legal wording with a lawyer before it goes on a slide.

## Healthcare: practices, clinics, care homes

German doctors drown in paper that still arrives by fax, and the law makes cloud AI for patient data hard. A tool on the practice's own computer avoids the cloud rules entirely.

**The pain, sourced:**

- Contract doctors lose about 61 days a year to bureaucracy; 91% feel overloaded and 61% think about retiring early (Civey for KBV, cited on a KBV page updated June 2026). [source](https://www.kbv.de/positionen/dossiers/freiberuflichkeit-und-selbstverwaltung/wie-buerokratie-und-regulierung-den-praxisalltag-belasten)
- Hospital doctors and nurses spend about 3 hours a day on documentation, about a third of their time (DKI survey for DKG, Aug 2024). [source](https://www.dkgev.de/dkg/presse/details/drei-verlorene-stunden-fuer-die-patientenversorgung-buerokratie-frisst-zeit-und-verschaerft-das-fachkraefteproblem/)
- 97% of hospital staff still send discharge letters by fax; only about 1 in 6 practices receives them digitally (reported Dec 2025). [source](https://www.aerztezeitung.de/Politik/Wenn-die-Klinik-Faxe-in-die-Praxis-schickt-461345.html)

**The rules:**

- Since July 2024, §393 SGB V lets practices process health data in a cloud only if the provider has a BSI C5 attestation and processes in the EU; the KBV says practices must demand that proof (Sept 2026). [source](https://www.kbv.de/praxis/tools-und-services/praxisnachrichten/2026/09-03/serie-it-sicherheit-teil-15-pvs-in-der-cloud-das-sollten-praxen-beachten)
- Under §203 StGB, giving a provider's staff the mere possibility to read patient data can count as disclosure. According to one law firm's analysis, a model on the practice's own hardware is not a cloud service under §393 and discloses nothing. [source](https://kleiboldt.de/blog/203-stgb-cloud-ki/)
- Keep Papierkram in "organise and retrieve". If it suggested diagnoses or treatment it could become medical-device software (MDR Rule 11) and high-risk under the EU AI Act.

| Use case | Who | Timeline or view | Tool to build |
| --- | --- | --- | --- |
| Patient timeline from Arztbriefe, lab results, discharge letters | GP, specialist | one dated timeline per patient, filter by medication | `patient_timeline(patient)` |
| Incoming fax and letter triage | front desk (MFA), practice owner | table: sender, patient, urgency, action, sorted by deadline | `triage_inbox()` |
| Health-insurer (Krankenkasse, MD) letters and deadlines | practice manager, billing | deadline timeline, "due this week" | `get_deadlines(scope)` (exists) |
| Referrals sent and answered | GP, specialist | status table per referral | `referral_status()` |
| Search in dictated voice memos | doctor | memo plays from the right second | `search_files` on audio (exists) |
| Care home resident file | nurses, care manager | resident timeline: medication changes, incidents, relatives' calls | `resident_timeline(name)` |
| Case conference recordings | MVZ team | action table per person | `extract_actions(meeting)` |

**Existing tools:** CGM DokuAssistent, Noa Notes, Eudaria, ClinicOS, Doctolib AI. All focus on dictation and writing letters inside one practice system; none indexes a mixed pile of incoming files. Whether any runs fully on-device is not verified.

## Law firms, tax advisors, notaries

Most German lawyers work alone or in tiny firms, and they already paste client files into cloud AI that their professional rules restrict. A local tool gives them the speed without the confidentiality problem.

**The pain, sourced:**

- 166,504 lawyers were admitted on 1 Jan 2025; 83% of individual members held a single admission (BRAK). [source](https://www.brak.de/presse/presseerklaerungen/der-brak-2025/mitglieder-und-fachanwaltsstatistik-zum-01012025/)
- In a Bavarian bar association survey (558 firms), 88% of firms had 1–10 staff; among firms using AI, 69% use ChatGPT and 71% DeepL. [source](https://www.bayerischer-anwaltverband.de/site/assets/files/1765/umfrage_zur_ki_nutzung_der_bay_anwaltschaft.pdf)
- Lawyers and paralegals lose up to 2.3 hours a week searching for documents they never find (IDC, 2012, several countries; old, label it so). [source](https://metajure.com/lawyers-waste-six-hours-a-week-on-document-management-issues-2/)
- A missed deadline is described as the most common liability case; one 2025 ruling (OLG, 3 U 25/24) awarded about €70,000 for a missed Frist. Quote the case, not a percentage. [source](https://www.erbrechtsiegen.de/anwaltshaftung-70000-euro-fristversaeumnis/)

**The rules:**

- The BRAK AI guidance (Dec 2024): confidentiality (§43a BRAO) applies to AI; client data may reach an AI provider only under §43e BRAO, with a contract, a secrecy duty and purpose limits; the lawyer must check every output. [source](https://www.brak.de/fileadmin/service/publikationen/Handlungshinweise/BRAK_Leitfaden_mit_Hinweisen_zum_KI-Einsatz_Stand_12_2024.pdf)
- If no third party ever gets access, the §43e and §203 StGB outsourcing duties arguably do not arise. That is an inference, not a quote: have a lawyer confirm.
- EU AI Act: Annex III 8(a) covers AI used by courts, not a private firm's document search, so Papierkram is most likely not high-risk; the Annex III date also moved to 2 Dec 2027. [source](https://www.regulation-ai.eu/en/annex-iii/)

| Use case | Who | Timeline or view | Tool to build |
| --- | --- | --- | --- |
| Case chronology (Sachverhalt) from letters, emails, memos | litigator | timeline of facts, each linked to its file | `case_timeline(matter)` |
| Deadline control (Fristenkontrolle) from court letters | deadline clerk, partner | table: service date, Frist, Vorfrist, status | `propose_deadlines(file)` |
| Due-diligence data room triage | M&A associate | table: parties, dates, amounts, change-of-control clause | `extract_clauses(files, clause)` |
| Find a clause across contracts | any lawyer | matching files with the passage highlighted | `search_files` (exists) |
| Client intake from a voice memo or call | solo lawyer, notary | facts, parties and open actions | `intake_from_audio(file)` |
| beA and mail triage | assistant | inbox table by matter and urgency | `triage_inbox()` (shared with healthcare) |
| Tax assessments and receipts | tax advisor | objection-deadline timeline plus receipts table | `get_deadlines` + `receipts_table()` |

## Other segments worth one slide (ideas, not researched)

| Segment | Their files | The killer question |
| --- | --- | --- |
| Private households (today's demo) | Finanzamt letters, bills, contracts, voice memos | "What do I have to do, and by when?" |
| Tax advisors | tax assessments, receipts, client letters | "Which objection deadlines run out this month?" |
| Notaries | deeds, powers of attorney, IDs | "Do the dates and IDs match across this deed's papers?" |
| Psychotherapists | session notes, insurer requests | "What did the insurer ask for, and by when?" |
| HR and works councils | contracts, warnings, minutes | "Which notice periods apply to this person?" |
| Journalists | leaked documents, interview recordings | "Where does anyone mention this name?" |
| Public offices | classified or air-gapped files | works fully offline |

## Alternatives and competitors

None found is local-only, reads audio and photos, and targets small practices. The search was not exhaustive.

| Tool | Field | Where it runs | Price (public or reported) |
| --- | --- | --- | --- |
| [Harvey](https://harvey.ai) | law, enterprise | cloud | by quote; $1,200–2,000 per seat a month reported, unconfirmed |
| [Legora](https://legora.com) | law | cloud, Munich office | by quote |
| [Noxtua (Beck)](https://www.noxtua.com) | law, Germany | sovereign cloud (Telekom) | by quote |
| [Libra (Wolters Kluwer)](https://libratech.ai) | law, Germany | cloud in the EEA | from about €900 per user a year (sources conflict) |
| [DeepJudge](https://www.deepjudge.ai) | law firm knowledge search | cloud or on-premises | by quote, large firms |
| [CGM DokuAssistent](https://www.cgm.com/deu_de/loesungen/praxissoftware/zusatzprodukte/cgm-one-dokuassistent.html) | medical practices | inside CGM practice software | not checked |
| [Noa Notes](https://noa.ai/de/noa-notes-allgemeinaerzte), [Eudaria](https://www.eudaria.de/) | medical dictation | not checked | not checked |
| [AnythingLLM](https://anythingllm.com), PrivateGPT | anyone | local, do-it-yourself | free desktop app |

- **Against cloud legal AI:** no §43e contract, no client consent, no data leaving the firm.
- **Against practice-software AI:** works across every incoming file, not only inside one system.
- **Against do-it-yourself local kits:** ready-made fields, deadlines, timelines and audio, set up in minutes.

## Positioning options

Recommended for today: option B. Gökhan decides after a brainstorm with the team.

| Option | One-line positioning | Demo story | Strength | Risk |
| --- | --- | --- | --- | --- |
| A. Households | "Your paperwork, understood. Never uploaded." | Finanzamt letter, menus, voice memo (built) | relatable, demo works | small willingness to pay |
| **B. Household demo, professional market** | "The private AI assistant for people who cannot use the cloud." | today's demo, then one slide: doctors and lawyers | no new build, shows a business | two audiences in 2 minutes |
| C. Law firms first | "Your case files, searchable and on a timeline, without §43e paperwork." | court letter to Frist; case chronology | strongest legal argument, paying buyers | needs legal demo files and a timeline tool |
| D. Healthcare first | "Every fax and Arztbrief on one patient timeline, inside the practice." | fax triage; patient timeline | strongest pain and rules (§393 SGB V) | medical-device line; sensitive demo data |

Taglines to test: "AI for files you are not allowed to upload." · "The cloud is not an option. Papierkram is." · "Confidential by design: it cannot leak what it never sends."

## Pitch deck: starting outline

Submission: 2-minute video plus 6-page PDF ([PITCH.md](PITCH.md) has the script).

1. **Problem:** the files that matter most are the ones professionals may not upload. One number: 61 days a year of paperwork per doctor, or 83% of lawyers working alone.
2. **Solution:** Papierkram, a private AI file assistant. Wi-Fi off.
3. **Demo:** drop a letter, chat, timeline, voice memo (existing cut).
4. **How it runs locally:** 4 small open models, about 8 GB, no API keys.
5. **Who needs it:** healthcare and law firms, each with one rule (§393 SGB V, §43e BRAO) and one use case.
6. **Why us, why now:** small models became fast enough on a normal laptop this year.
7. **Next:** a pilot with one practice and one law firm; Windows on AMD; audit log.

**Future feature for slide 7: Papierkram watches your deadlines.** A scheduled job checks all files every morning and reports what is overdue, due this week, or looks wrong (duplicate bill, already paid, late fee), with advice from the local model. A first version runs today: `scripts/due_soon.py` (see [DEMO_PLUS.md](DEMO_PLUS.md)). Pitch line: "Papierkram doesn't wait to be asked." Household: bills and late fees. Law firm: every Frist and Vorfrist per matter. Practice: insurer requests, follow-ups, unanswered referrals.

**Brainstorm prompts:** Which sentence would a doctor or lawyer repeat to a colleague? Which demo moment gets the "wow"? Do we show professional data, or only talk about it? What do we charge? Which competitor, if any, do we name?

## Gökhan's tasks for today

Positioning settled by 15:00 so slides and the voice-over can follow.

- [ ] Read this file, `PITCH.md` and `../team/TEAM_PITCH.md`
- [ ] Pick a positioning option (A–D) with Saif, and one tagline
- [ ] Choose one number and one rule per field; open each source page before using a number
- [ ] Mock up the two killer timelines: patient timeline and case chronology
- [ ] Write the tool list for the chosen field and hand it to Saif for the API
- [ ] Draft slides 1, 5 and 7; keep the demo and architecture slides
- [ ] Rewrite the 2:00 voice-over for the chosen option (about 245 words)
- [ ] Ask a lawyer or doctor, if reachable, whether the pitch sentence sounds true

**Open questions:** professional demo files or household only? Legal claims on a slide without a lawyer's check? Pricing: per seat, licence, or hardware bundle?

Sources were researched on 11 Dec 2026; the full list is in the live doc.
