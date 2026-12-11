# Demo flow check: household

Asked through the chat agent on :3005, 11.12.2026 16:07. Test data only.

## PASS: What have you prepared for me?

- time: 3.3 s (first words after 1.1 s)
- tools: manage_draft({"action": "list"})
- expected: €|EUR|Euro

> I have prepared four payment cards for you:
> 
> 1. **NetzPlus GmbH** (due 14 Dec): 44.99 € - **blocked** because the IBAN fails its checksum; check it before paying.
> 2. **Stadtwerke Musterstadt** (due 16 Dec): 133.40 € - ready to pay.
> 3. **Heizung & Sanitär Meyer** (due 20 Dec): 386.75 € - ready to pay.
> 4. **Lena Park Design** (due 23 Dec): 1,250.00 € - **blocked** because the IBAN fails its checksum; check it before paying.
> 
> Two cards are blocked due to IBAN errors. You can edit the letters or mark them as paid using the buttons on each card.

## PASS: What do I have to pay in the next two weeks?

- time: 3.1 s (first words after 1.6 s)
- tools: get_deadlines({"from": "2026-12-11", "to": "2026-12-25"})
- expected: 44,99|44.99, 133,40|133.40, 386,75|386.75

> You have four payments due in the next two weeks, totaling 1,815.14 EUR:
> 
> - 2026-12-14: 44.99 EUR for the invoice from NetzPlus GmbH
> - 2026-12-16: 133.40 EUR outstanding balance from Stadtwerke Musterstadt
> - 2026-12-20: 386.75 EUR for Heating & Plumbing Meyer invoice
> - 2026-12-23: 1,250.00 EUR for Logo Refresh and Pitch Deck Services

## PASS: Is anything overdue?

- time: 2.0 s (first words after 1.4 s)
- tools: get_deadlines({})
- expected: Stadtwerke|no|nothing|nichts

> No bills are overdue. The earliest payment is due on 2026-12-14 for 44,99 EUR from NetzPlus GmbH.

## PASS: Which invoices are already paid?

- time: 3.9 s (first words after 2.4 s)
- tools: search_files({"query": "invoices paid", "category": "bills"}), read_files({"ids": ["f_kbd3b"], "question": "Which invoices are already paid?"})
- expected: 77812|bookshop|Buchhandlung

> Only one invoice is marked as paid: the receipt for three tax law books from Buchhandlung (Rechnung 77812) dated 15.11.2026, for 89.70 EUR, which states "Betrag dankend per Karte erhalten. Diese Rechnung ist bereits bezahlt" (amount received via card. This invoice is already paid). The other three invoices (Logo Refresh, NetzPlus, Heating & Plumbing) are still unpaid.

## CHECK: What is on my sticky note?

- time: 2.2 s (first words after 1.3 s)
- tools: search_files({"query": "sticky note", "category": "notes"})
- expected: 23.12|23 Dec, Ramipril, 386,75|386.75; missing: 23.12|23 Dec

> Your sticky note lists four urgent tasks: pick up your Ramipril prescription, call your mother for her birthday on December 19, transfer 386.75 Euro to Meyer, and remember that your Baufix payment is due on December 23.

## PASS: Show me everything about the heating repair

- time: 5.4 s (first words after 2.6 s)
- tools: search_files({"query": "heating repair"})
- expected: Meyer, 386,75|386.75

> **Invoice: Heating & Plumbing Meyer** sent you a bill for 386.75 EUR on 06.12.2026 for a gas heater repair, including a 45 EUR travel fee, 170 EUR labor, and an 110 EUR replacement ignition electrode; payment is due by 20.12.2026.
> 
> **Notiz: Baufix und Rezept abholen** reminds you to pick up your Baufix and Ramipril prescription and to pay the Meyer invoice.
> 
> **Household: open matters (Note, 11.12.2026)** notes that you should collect receipts for the heating repair for your 2025 tax return and check your Rundfunkbeitrag and car cancellation.
