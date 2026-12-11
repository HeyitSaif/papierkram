# Papierkram inbox drop-zone QA walk

Target: http://127.0.0.1:3007/dashboard (local test copy, invented test data)
Walk run by a Haiku subagent driving ego-browser. Report written by the main session from the subagent's findings, because the subagent's own Write was refused.

| Step | Result | What was seen | Timing | Screenshot |
|---|---|---|---|---|
| 1. Load dashboard | PASS | Search placeholder "Find a file: ..."; dashed drop card "Drop letters, photos, PDFs or voice memos"; "Due soon" section present (empty at start) | - | 01-dashboard.png |
| 2. Search "broadcasting fee" | PASS | Dropdown lists "Rundfunkbeitrag Anmeldung Ihrer Wohnung" (letters, 2026-10-05); box shows "13 ms" | - | 02-search.png |
| 3. Simulated drop of 2 PDFs | PASS | Two rows showing "Sending to this Mac" | within 3 s | 03-dropped.png |
| 4. Wait for "Filed" | PASS | Both rows "Filed" at the first 10 s check. Row 1 "Filed - filed under work" (Spreebank Kontoauszug). Row 2 "Filed - filed under bills" with red "Due 15.12: pay 63,08 EUR" (Payment Reminder) | under about 15 s (upper bound) | 04-filed.png |
| 5. Reload, Prepared / Due soon | PASS | "Prepared for you": "Pay 63,08 EUR to Beitragsservice", due Tue 15 Dec. "Due soon": DEC 15, "Make the payment", 63,08 EUR, 4d | - | 05-reload.png |
| 6. Duplicate drop (first file only) | PASS | "Payment Reminder: Broadcasting Fee" with "Already in your brain, not added twice" | wait 5 s | 06-duplicate.png |
| 7. Open a row | PASS | File viewer opened with an embedded PDF for the Payment Reminder | - | 07-viewer.png |

## Console
Not fully captured. The subagent could only read buffered messages, not the messages from page load. The messages it could read were benign: React DevTools info, "[HMR] connected", "[Fast Refresh] done in 8453ms". No errors were seen in that window. A full console read from a fresh load is still outstanding.

## Deviations and notes
- In step 2 the first Escape call failed because of an unsupported option. The retry worked.
- Step 3 script ran as written: `section.dk-inbox` exists and the drop card is a button.
- The red due line in step 4 was confirmed visually.
- Step 4 timing is an upper bound: the first status check was at 10 s and both rows were already Filed.
