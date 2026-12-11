# Walk: patient (Max Mustermann), http://127.0.0.1:3013/dashboard

Walker: Haiku ego-browser, task space 95 (new), 11 Dec 2026. Test data only. No Copy, Calendar, Mark paid, Done or Dismiss clicked.
Overall: **FAIL** at step 5 (chat answer 1 contains a detail the files I opened do not support).

| Step | Result | What I saw | Seconds | Screenshot |
|---|---|---|---|---|
| 1 Dashboard | PASS (deadlines group names differ) | Trust line "On this Mac. Nothing leaves it." Find box and drop card above "Prepared for you". Deadlines panel groups: "Overdue", "Later this month" and "Due soon" (no "This week" group). Overdue: "NOV 27 Follow-up appointment with the general practitioner, 14d overdue". Later: "DEC 22 Send the required documents", "JAN 1 Thoracic X-ray control", "JAN 2 Patient appointment for long-term EKG and echocardiography" (02.01 ECG/echo present), "JAN 7 Stellung in vier Wochen". | - | 01_dashboard.png |
| 2 Prepared card | PASS (wording issue) | One card, "Letter to Muster BKK: send discharge letter", badges "Letter / due Tue 22 Dec / ready". Nothing cut off, no overflow. Body text: "A cover letter to Muster BKK quoting your Aktenzeichen **sind erfunden.**: you send the discharge letter..." | - | 02_card.png |
| 3 Source file | PASS | "Discharge letter: Klinikum Musterstadt" opens the scan (1240 px image loaded, no broken icon) with Facts panel, then "Back to overview". | - | 03_file_view.png |
| 4 Find box | PASS | "Ramipril" shows 3 results while typing (Labor Dr. Lindqvist, Discharge letter, Diktat). Clicking "Discharge letter: Klinikum Musterstadt" opens the file. | - | 04_find.png, 05_find_result_file.png |
| 5a Chat Q1 "Which medication was changed?" | **FAIL** (detail not supported) | "Das Medikament, das geändert wurde, ist Ramipril. Im Entlassbrief vom 20. November 2026 wurde Ramipril auf 5 mg verschrieben **(früher 10 mg)**." Sources named: Diktat, Discharge letter, Medical Referral Form: Cardiology +1. Ramipril 5 mg is in the discharge letter and the Diktat. "früher 10 mg" does not appear in the Discharge letter or the Diktat I opened. The referral-form check was inconclusive. | Not measured reliably (poll ran to its 60 s cap) | 06_chat_q1.png |
| 5b Chat Q2 "What does the health insurer need, and by when?" | PASS | "The health insurer (Muster BKK) needs two documents by December 22, 2026: your certificate of incapacity from November 21, 2026, and your discharge letter". Source named: "Krankengeld-Service letter: missing documents". Answer is in English; the question is in English too. | About 2-5 s (estimate) | 07_chat_q2.png |
| 6 Overall | see problems | | | |

"Mental hearing": not seen on this story.

## Problems, worst first
1. **Invented detail in chat answer 1**: "früher 10 mg" is not in the Discharge letter or the Diktat. Judge-visible, unsupported fact. (06_chat_q1.png)
2. **Test-data note leaks into the card**: "A cover letter to Muster BKK quoting your Aktenzeichen sind erfunden.: ..." shows "sind erfunden" ("are invented") in the italic body text, a German/English mix and a stray colon after a full stop. (02_card.png)
3. **Diktat transcript misspellings in Facts**: the Diktat Facts read "Namibri 5 Milligramm", "Pleumonie", "Rami Pril", "Kontrolle nach Pleumonie". For a judge this reads as wrong data. (08_diktat_file.png)
4. Minor: no "This week" group in the deadlines panel; the group is labelled "Due soon". Card says "Everything is in your brain." (jargon).
