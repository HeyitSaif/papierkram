# Walk: expat (Tom Mathew) at http://127.0.0.1:3011/dashboard, 11 Dec 2026

Task space 94, page p1. Screenshots in `expat/`. Seconds are measured by the walker's script (send to answer visible), the UI's own timer is in brackets.

| Step | Result | What was seen | Seconds | Screenshot |
|---|---|---|---|---|
| 1 Dashboard | PASS | Trust line "On this Mac. Nothing leaves it." visible. Find box and inbox drop card sit above "Prepared for you". Deadlines panel "Due soon" with group "This week" only (6 items, Dec 15 to Dec 18, amounts shown where present, e.g. "63,08 €"). No "Overdue" or "Later" group. The 12 Jan appointment is not in the deadlines list. | - | 01_dashboard.png, 08_deadlines_scrolled.png |
| 2 Prepared cards | FAIL | Payment "Pay 63,08 € to Beitragsservice" = ready. Letter "Letter to Krankenkasse Spree: send latest payslip and passport photo" = blocked, reason shown as "missing: a passport photo". Appointment "Appointment 12.01.2027: 4 of 7 documents ready" = ready. **Failures:** the IBAN in the Payment card is cut off with an ellipsis ("DE72 0909 0027 0049 271…"). The Appointment card says "All checks passed" while its own list shows two open items (passport photo, last three payslips) and the heading says 4 of 7. | - | 02_card.png, 01_dashboard.png |
| 3 Source file | PASS | "Bitte überweisen Sie 63,08 Euro bis spätestens 15.12.2026." opened the file view. The PDF page renders (no broken image). Facts panel: 63.08 EUR, deadline 2026-12-15, reference 492 718 305, sender Beitragsservice. "Back to overview" used. | - | 03_file_view.png |
| 4 Find box | PASS | Typing "Rundfunk" showed 5 results in 31 ms. Clicking "Rundfunkbeitrag Anmeldung Ihrer Wohnung" opened the letter: the image renders and Facts are filled. | - | 04_find_results.png, 05_find_opened.png |
| 5a Chat Q1 "Did I pay the Rundfunkbeitrag?" | PASS | "No, you have not paid the Rundfunkbeitrag. ... (55.08 Euro) has not been received ... total due 63.08 Euro. You must pay this amount by 15.12.2026." Sources listed: Rundfunkbeitrag Anmeldung Ihrer Wohnung, Voice memo: German letters before Christmas, Payment Reminder: Beitragsservice. | ~12 [UI 15.6] | 06_chat_q1.png |
| 5b Chat Q2 "What do I need for my Blue Card appointment, and what's missing?" | PASS (note) | Lists seven originals; says the "current biometric passport photo" and "the last three payslips" are missing. The answer says "biometric passport photo", not the word "Passfoto". The dashboard shows "1 of 3 in your brain" for payslips, so "last three payslips" is only partly right. Sources listed: Invitation to Interview – EU Blue Card, Voice memo: German letters before Christmas. | ~9 | 07_chat_q2.png |
| 6 Other | see problems | Mixed English and German on cards ("not in your brain", "bring the original", "Passfoto", "Gehaltsabrechnung"). | - | 01_dashboard.png |

## Result: FAIL at step 2 (cards)

The expected cards and states are there and the file previews, find and both chat answers are right. Step 2 fails because the IBAN is cut off and the appointment card contradicts itself.

## Problems, worst first

1. **Appointment card says "All checks passed" while 2 of 7 documents are missing** (01_dashboard.png). Its heading says "4 of 7 documents ready" and its list marks the passport photo and last three payslips open. A judge will read this as a false green check.
2. **IBAN truncated on the Payment card** ("DE72 0909 0027 0049 271…", 02_card.png). The brief asks that the IBAN stays on one line and nothing is cut off.
3. **Deadlines panel has no "Later" group and omits the 12 Jan appointment** (08_deadlines_scrolled.png). The panel only shows "This week".
4. Minor: chat answer to Q2 says all three payslips are missing although the card shows one of three in the brain (07_chat_q2.png). Mixed-language labels on cards (01_dashboard.png).
