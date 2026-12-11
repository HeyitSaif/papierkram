# Demo flow check: household

Asked through the chat agent on :3003, 11.12.2026 15:42. Test data only.

## PASS: What have you prepared for me?

- time: 10.0 s (first words after 1.6 s)
- tools: manage_draft({"action": "list"})
- expected: €|EUR|Euro

> I have prepared four payment cards for you:
> 
> **Ready to act:**
> - Pay 133.40 € to Stadtwerke Musterstadt by Dec 16 (reminder letter)
> - Pay 386.75 € to Heizung & Sanitär Meyer by Dec 20 (invoice)
> 
> **Blocked cards (need action):**
> - Pay 44.99 € to NetzPlus GmbH by Dec 14 (blocked)
> - Pay 1,250 € to Lena Park Design by Dec 23 (blocked)
> 
> The two blocked cards need your attention—likely missing confirmation or a required step before they can be processed. Check the details on the right pane for what's missing.

## PASS: What do I have to pay in the next two weeks?

- time: 3.9 s (first words after 2.2 s)
- tools: get_deadlines({"from": "2026-12-11", "to": "2027-12-25"})
- expected: 44,99|44.99, 133,40|133.40, 386,75|386.75

> In the next two weeks, you have the following payments due:
> 
> *   **2026-12-14:** 44.99 EUR for the invoice from NetzPlus GmbH.
> *   **2026-12-16:** 133.40 EUR for the outstanding balance from Stadtwerke Musterstadt.
> *   **2026-12-20:** 386.75 EUR for the invoice from Heating & Plumbing Meyer.
> *   **2026-12-23:** 1,250.00 EUR for the invoice regarding Logo Refresh and Pitch Deck Services.

## CHECK: Is anything overdue?

- time: 1.8 s (first words after 1.3 s)
- tools: get_deadlines({})
- expected: Stadtwerke; missing: Stadtwerke

> No bills are overdue. The earliest payment is due on December 14th for 44.99 EUR from NetzPlus GmbH.

## PASS: Which invoices are already paid?

- time: 4.0 s (first words after 3.0 s)
- tools: search_files({"query": "invoices paid", "category": "bills"}), read_files({"ids": ["f_kbd3b"], "question": "Is this invoice paid?"})
- expected: 77812|bookshop|Buchhandlung

> Only the receipt for the three tax law books (Buchhandlung, 89.70 EUR, invoice 77812, dated 2026-11-15) shows that the payment has already been made; the other three invoices (Logo Refresh, NetzPlus internet, Heating & Plumbing) are still unpaid.

## CHECK: What is on my sticky note?

- time: 1.4 s (first words after 0.1 s)
- tools: none
- expected: 23.12|23 Dec, Ramipril, 386,75|386.75; missing: 23.12|23 Dec, Ramipril, 386,75|386.75

> I don't have access to your sticky notes. My tools allow me to search your files (letters, bills, notes, etc.) and read their contents, but there is no specific function to retrieve or display sticky notes.
> 
> Could you clarify what you are looking for? If you have a specific topic or name in mind, I can search your files for it.

## PASS: Show me everything about the heating repair

- time: 7.9 s (first words after 4.0 s)
- tools: search_files({"query": "heating repair"})
- expected: Meyer, 386,75|386.75

> Here is everything about the heating repair:
> 
> **Invoice: Heating & Plumbing Meyer** (dated 06.12.2026)
> Heizung & Sanitär Meyer has issued an invoice for the gas heater repair in Apartment 3. The total amount is **386.75 EUR**, broken down as follows:
> *   Travel fee: 45.00 EUR
> *   Labor (2.5 hours): 170.00 EUR
> *   Replacement part (ignition electrode): 110.00 EUR
> *   VAT (19%): 61.75 EUR
> You must pay this invoice within 14 days, so the deadline is **20.12.2026**.
> 
> **What to do:**
> *   **Pay the invoice:** Transfer 386.75 EUR to Heizung & Sanitär Meyer by 20.12.2026. This is already prepared in your draft.
> *   **Keep the receipt:** The note "Household: open matters" (dated 11.12.2026) reminds you to collect this invoice as proof for your 2025 tax return, which must be submitted by 15.01.2027.
