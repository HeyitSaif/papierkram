# Demo flow check: household

Asked through the chat agent on :3005, 11.12.2026 15:53. Test data only.

## PASS: What have you prepared for me?

- time: 3.0 s (first words after 1.1 s)
- tools: manage_draft({"action": "list"})
- expected: €|EUR|Euro

> You have four prepared cards: two are ready to go, but two are blocked because the IBAN numbers fail their checksum check.
> 
> **Ready to pay:**
> *   **133.40 €** to Stadtwerke Musterstadt (due 16.12.)
> *   **386.75 €** to Heizung & Sanitär Meyer (due 20.12.)
> 
> **Blocked (check IBAN first):**
> *   **44.99 €** to NetzPlus GmbH (due 14.12.)
> *   **1,250.00 €** to Lena Park Design (due 23.12.)

## PASS: What do I have to pay in the next two weeks?

- time: 3.2 s (first words after 1.5 s)
- tools: get_deadlines({"from": "2026-12-11", "to": "2026-12-25"})
- expected: 44,99|44.99, 133,40|133.40, 386,75|386.75

> You have four payments due in the next two weeks, totaling 1,815.14 EUR:
> 
> - 2026-12-14: 44.99 EUR for the invoice from NetzPlus GmbH
> - 2026-12-16: 133.40 EUR outstanding balance from Stadtwerke Musterstadt
> - 2026-12-20: 386.75 EUR from the Heating & Plumbing Meyer invoice
> - 2026-12-23: 1,250.00 EUR for the Logo Refresh and Pitch Deck Services invoice

## PASS: Is anything overdue?

- time: 1.9 s (first words after 1.3 s)
- tools: get_deadlines({})
- expected: Stadtwerke|no|nothing|nichts

> No bills are overdue. The earliest payment is due on 2026-12-14 for 44,99 EUR from NetzPlus GmbH.

## PASS: Which invoices are already paid?

- time: 3.3 s (first words after 2.3 s)
- tools: search_files({"query": "invoices paid", "category": "bills"}), read_files({"ids": ["f_kbd3b"], "question": "Which invoices are already paid?"})
- expected: 77812|bookshop|Buchhandlung

> Only one invoice is already paid: the receipt for three tax law books (89.70 EUR) from Buchhandlung, dated November 15, 2026, which explicitly states "Diese Rechnung ist bereits bezahlt" (this invoice is already paid). The other three invoices (Logo Refresh, NetzPlus internet, and Heating & Plumbing) are still unpaid.

## CHECK: What is on my sticky note?

- time: 2.1 s (first words after 1.3 s)
- tools: search_files({"query": "sticky note", "kind": "text"})
- expected: 23.12|23 Dec, Ramipril, 386,75|386.75; missing: 23.12|23 Dec

> Your sticky note lists four urgent tasks: pick up the Baufix invoice on December 23, collect your Ramipril prescription by December 19, transfer 386.75 to Meyer, and call your mother for her birthday on December 19.

## PASS: Show me everything about the heating repair

- time: 13.8 s (first words after 3.0 s)
- tools: search_files({"query": "heating repair"})
- expected: Meyer, 386,75|386.75

> **Invoice: Heating & Plumbing Meyer** sent you a bill for 386.75 EUR on 06.12.2026 for a gas heater repair (including a new ignition electrode), which is due by 20.12.2026.
> 
> **Your note** lists this payment as a task and also reminds you to pick up your Baufix prescription and your mother’s birthday call by 23.12.2026.
> 
> **Your household note** says to keep the Meyer invoice as proof of work costs for your 2025 tax return (deadline 15.01.2027).
