# Walk: household (Erika Beispiel) at http://127.0.0.1:3012/dashboard, 11 Dec 2026

Task space 94, page p1. Screenshots in `household/`. Seconds are measured by the walker's script (send to answer visible), the UI's own timer is in brackets.

| Step | Result | What was seen | Seconds | Screenshot |
|---|---|---|---|---|
| 1 Dashboard | PASS | Trust line "On this Mac. Nothing leaves it." visible. Find box and drop card sit above "Prepared for you". Deadlines panel has "This week" and "Later this month" groups with amounts (e.g. 44,99 €, 133,40 €, 386,75 €, 1250,00 €). No "Overdue" group (nothing overdue). | - | 01_dashboard.png |
| 2 Prepared cards | FAIL | Expected four payments, all present with correct states: "Pay 44,99 € to NetzPlus GmbH" = blocked, reason "the IBAN fails its checksum: check it before paying". "Pay 133,40 € to Stadtwerke Musterstadt" = ready. "Pay 386,75 € to Heizung & Sanitär Meyer" = ready. "Pay 1.250,00 € to Lena Park Design" = blocked, same IBAN checksum reason. **Failure:** the IBAN in the NetzPlus card ("DE00 1234 5678 9000 000…") and in the Lena Park card ("DE00 9876 5432 1000 000…") is cut off with an ellipsis. The Stadtwerke reference "Vertragskonto 8800 1234…" is cut off too. | - | 01_dashboard.png |
| 3 Source file | FAIL (defect) | "From Mahnung: Stadtwerke Musterstadt" opened the scan (image renders, no broken icon). **Defect:** the Facts panel "Money" row shows raw text "IMAGE: This is a German debt collection notice (Mahnung) from a fictional utilit…" instead of an amount. "Back to overview" used. | - | 03_file_view.png |
| 4 Find box | PASS | Typing "Meyer" showed 3 results in 29 ms (Invoice: Heating & Plumbing Meyer, Notiz: Baufix und Rezept abholen, Household: open matters). Clicking the invoice opened the file with image and Facts. **Defect:** the Facts "Money" row reads "386,75 EUR **Gesamtbetrag** **386,75 EUR**", with raw markdown asterisks. | - | 04_find_results.png, 05_find_opened.png |
| 5a Chat Q1 "What do I have to pay in the next two weeks?" | PASS | "You have four payments due in the next two weeks totaling 1,815.14 EUR: Dec 14: 44.99 EUR ... Dec 16: 133.40 EUR ... Dec 20: 386.75 EUR ... Dec 23: 1,250.00 EUR." The sum is correct. Source tag "deadlines · 7". | ~4 [UI not captured] | 06_chat_q1.png |
| 5b Chat Q2 "Which invoices are already paid?" | PASS | "The only invoice you have paid is the one for three tax law books from Buchhandlung on November 15, 2026, for 89.70 EUR, which you paid by card. The other invoices (NetzPlus, Stadtwerke, Heating & Plumbing Meyer, and Lena Park Design) are still unpaid." Source: "Receipt: Books" (searched "paid", 5 files). | ~2 to answer start; full answer [UI 6 s] | 07_chat_q2.png |

## Result: FAIL at step 2 (cards)

The four expected payments, states, find box and both chat answers are right, and the file previews load. Step 2 fails because the IBANs and the reference are cut off. Step 3 has a visible defect: raw "IMAGE:" caption text in the Facts panel.

## Problems, worst first

1. **Raw text in the Facts panel**: the Stadtwerke file shows "IMAGE: This is a German debt collection notice (Mahnung) from a fictional utilit…" as the Money value (03_file_view.png). The Meyer file shows "**Gesamtbetrag**" with literal asterisks (05_find_opened.png). Both look broken to a judge.
2. **IBANs and reference cut off on the cards** (01_dashboard.png): NetzPlus "DE00 1234 5678 9000 000…", Lena Park "DE00 9876 5432 1000 000…", Stadtwerke reference "Vertragskonto 8800 1234…".
3. **Number format and language mix**: the Due soon list shows "1250,00 €" while the card shows "1.250,00 €" (01_dashboard.png text). Labels mix English and German: "Nutzer", "Mutter anrufen", "Household: open matters (Note, 11.12.2026)" and "not in your brain".
