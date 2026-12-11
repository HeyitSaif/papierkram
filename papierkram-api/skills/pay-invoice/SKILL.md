---
name: pay-invoice
description: A letter asks for money by a date and nothing says it is paid. Prepare the transfer (payee, IBAN, amount, reference, date) and check it before the user pays.
metadata:
  requires: amount due (rules pass), a payment word in the text, an open due date
  slots: payee, iban, amount, currency, reference, due
  checks: iban_mod97, sum_matches, not_paid (linked bank statement), due_in_future
  model: none
  outputs: copy, ics, epc
  priority: 1
---
# Pay an invoice

Built by code in `papierkram/proactive.py` (`_pay_card`). No model writes any number.

- The amount is the one the rules pass found on a "zu zahlen / offener Betrag / bitte überweisen" line.
- A newer letter with the same reference number replaces an older one (the reminder replaces the first bill).
- A bank statement linked to the letter is searched for a booking with this amount or payee.
- `GET /drafts/{id}/epc` gives the GiroCode (EPC QR) text for a banking app.
