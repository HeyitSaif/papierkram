# Demo flow check: household

Asked through the chat agent on :3003, 11.12.2026 15:46. Test data only.

## PASS: What have you prepared for me?

- time: 8.1 s (first words after 5.5 s)
- tools: manage_draft({"action": "list"})
- expected: €|EUR|Euro

> You have four payment cards prepared:
> 
> *   **Ready to pay:**
>     *   **133.40 €** to Stadtwerke Musterstadt (due 16.12.26).
>     *   **386.75 €** to Heizung & Sanitär Meyer (due 20.12.26).
> *   **Blocked (needs checking):**
>     *   **44.99 €** to NetzPlus GmbH (due 14.12.26): The IBAN number is invalid; please check the account number before paying.
>     *   **1,250.00 €** to Lena Park Design (due 23.12.26): The IBAN number is invalid; please check the account number before paying.
> 
> Use the buttons on the right to copy, print, or edit the letters.

## PASS: What do I have to pay in the next two weeks?

- time: 3.4 s (first words after 1.4 s)
- tools: get_deadlines({"from": "2026-12-11", "to": "2026-12-25"})
- expected: 44,99|44.99, 133,40|133.40, 386,75|386.75

> You have three payments due in the next two weeks:
> 
> *   **44.99 EUR** on **December 14** for the invoice from **NetzPlus GmbH** (file: *Rechnung: NetzPlus GmbH*).
> *   **133.40 EUR** on **December 16** for the outstanding balance from **Stadtwerke Musterstadt** (file: *Mahnung: Stadtwerke Musterstadt*).
> *   **386.75 EUR** on **December 20** for the invoice from **Heating & Plumbing Meyer** (file: *Invoice: Heating & Plumbing Meyer*).
> 
> There are also two invoices totaling **1,375.00 EUR** due on **December 23**: one for **1,250.00 EUR** for Logo Refresh and Pitch Deck Services, and another for a Baufix payment.

## PASS: Is anything overdue?

- time: 1.8 s (first words after 1.1 s)
- tools: get_deadlines({})
- expected: Stadtwerke|no|nothing|nichts

> No bills are currently overdue. The earliest payment is due in three days (December 14th) for 44.99 EUR from NetzPlus GmbH. All other deadlines fall in the future.

## PASS: Which invoices are already paid?

- time: 4.2 s (first words after 2.8 s)
- tools: search_files({"query": "invoices bills paid", "category": "bills"}), read_files({"ids": ["f_kbd3b"], "question": "Is this invoice already paid?"})
- expected: 77812|bookshop|Buchhandlung

> Only one invoice in your files is marked as paid: the 89.70 EUR receipt for three tax law books from Buchhandlung on 15.11.2026 (reference 77812), which states "Diese Rechnung ist bereits bezahlt" (this invoice is already paid). The other bills—Stadtwerke, Logo Refresh, NetzPlus, and Heating & Plumbing—are still outstanding.

## CHECK: What is on my sticky note?

- time: 2.1 s (first words after 1.5 s)
- tools: search_files({"query": "sticky note", "category": "notes"})
- expected: 23.12|23 Dec, Ramipril, 386,75|386.75; missing: 23.12|23 Dec

> Your sticky note lists four urgent tasks: pick up the Baufix by December 23, collect your Ramipril prescription, transfer 386.75 to Meyer, and call your mother for her birthday on December 19.

## PASS: Show me everything about the heating repair

- time: 6.7 s (first words after 3.8 s)
- tools: search_files({"query": "heating repair"})
- expected: Meyer, 386,75|386.75

> You have a heating repair invoice from **Heizung & Sanitär Meyer** dated December 6, 2026.
> 
> **What it is:**
> *   **Invoice:** Repair of the gas heater (Gastherme) in apartment 3.
> *   **Cost:** 386.75 EUR (45 EUR travel, 170 EUR labor, 110 EUR for a spark plug electrode).
> *   **Deadline:** You must pay by **December 20, 2026** (14 days from the invoice date).
> 
> **What to do:**
> *   **Pay the invoice:** There is a prepared payment card ready for you to pay the 386.75 EUR to Meyer.
> *   **Keep the receipt:** The note "Household: open matters" advises you to collect receipts for contractor costs, as these are needed for your 2025 tax return (deadline January 15, 2027).
