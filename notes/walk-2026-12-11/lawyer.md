# Walk: lawyer (Kanzlei Hartmann, case 12 O 345/26), http://127.0.0.1:3014/dashboard

Walker: Haiku ego-browser, task space 95 (new), 11 Dec 2026. Test data only. No Copy, Calendar, Mark paid, Done or Dismiss clicked.
Overall: **PASS** with notes (both chat answers contain the expected facts and name their files; no broken previews).

| Step | Result | What I saw | Seconds | Screenshot |
|---|---|---|---|---|
| 1 Dashboard | PASS | Trust line "On this Mac. Nothing leaves it." Find box and drop card above the cards area. Deadlines panel: "Due soon / This week / Later this month". "DEC 23 Defendant must reply to the lawsuit in writing." (Landgericht Musterstadt, Court Order: Service of Lawsuit, 12d) is in "Later this month" - the 23.12 written reply is present. Also DEC 14, 15, 15, 18 in "This week". No cards section (expected). | - | 01_dashboard.png |
| 2 Cards | N/A | No "Prepared for you" cards, as expected. | - | - |
| 3 Source file | PASS | Find result "Roof Inspection Report: Moisture Damage" opens the 3-page PDF: thumbnails and page 1 render, no broken icon. Facts panel present (People includes "Frau Petra Albers"). Back to overview works. | - | 03_find_result_file.png |
| 4 Find box | PASS | "Baufix" shows 6 results while typing; clicking a result opens the file. | - | 02_find.png, 03_find_result_file.png |
| 5a Chat Q1 "When must we answer the court in 12 O 345/26?" | PASS (date format note) | "You must reply to the court in writing by December 23, 2026 (two weeks after the lawsuit was served on December 9, 2026). There is also a mandatory oral hearing scheduled for Wednesday, February 3, 2027." Source named: "Court Order: Service of Lawsuit". Answer uses English date format, not 23.12.2026 / 03.02.2027. | Not measured reliably (my detection string was wrong; the answer was on screen by the 60 s cap) | 04_chat_q1.png |
| 5b Chat Q2 "Who is the witness for the water damage?" | PASS | "Frau Petra Albers (Schneider's neighbor) is listed as the witness for the water damage incident on October 2, 2026." Sources named: Court Order: Service of Lawsuit, Roof Case Meeting: Mr. Schneider (and Roof Inspection Report in the answer text). | 8 | 05_chat_q2.png |
| 6 Overall | see problems | "Mental hearing": not seen on the dashboard, in the chat answers, or in the PDF Facts I read. | - | - |

## Problems, worst first
1. **Name mismatch on the dashboard**: the meeting card is labelled "Bufix · Roof Case Meeting: Mr. Schneider", while the file and find box say "Baufix". A judge would read it as a typo. (01_dashboard.png)
2. **Duplicate, inconsistent payment cards**: "Payment of the outstanding invoice" (Roth & Partner, 8400,00 €) and "Payment for 8,400 euros" (Bufix) show the same 8.400 EUR figure in different formats ("8400,00 €", "8,400 euros", "8.400,00 EUR" in the source title). (01_dashboard.png)
3. **Mixed English/German labels**: "Deadline for the lawyer's report" and "Defendant must reply to the lawsuit in writing." sit next to German source titles such as "Mängelrügen zurück: Schlussrechnung 8.400,00 EUR". Chat answers are in English while questions are in English too. Minor.
